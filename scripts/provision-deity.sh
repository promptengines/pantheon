#!/bin/bash
# =============================================================================
# Pantheon — Per-Deity Provisioner
# =============================================================================
# Sets up one Hermes profile for one deity. Idempotent — safe to re-run.
#
# For the "default" profile, writes into $HERMES_HOME directly.
# For named profiles, writes into $HERMES_HOME/profiles/<name>/.
#
# Creates (only if missing — never overwrites existing content):
#   - config.yaml   (copied from templates/config.yaml.template)
#   - .env          (copied from templates/.env.template)
#   - SOUL.md       (copied from templates/SOUL.md.template; placeholder)
#   - cron/         (empty directory)
#   - $PANTHEON_ROOT/<Realm>/  (realm directory, if not already present)
#
# Usage:
#   bash scripts/provision-deity.sh <profile-name>
#
# Environment:
#   PANTHEON_ROOT  — repo root (auto-detected from this script's location)
#   HERMES_HOME    — defaults to $HOME/.hermes
#
# Exit codes:
#   0  success
#   2  usage error
#   3  unknown profile (not in DEITY_META table)
#   4  template files missing
# =============================================================================

set -euo pipefail

# ─── Setup ──────────────────────────────────────────────────────────────────

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PANTHEON_ROOT="${PANTHEON_ROOT:-$(cd "$SCRIPT_DIR/.." && pwd)}"
HERMES_HOME="${HERMES_HOME:-$HOME/.hermes}"
TEMPLATES="$PANTHEON_ROOT/templates"

RED='\033[0;31m'; GREEN='\033[0;32m'; YELLOW='\033[1;33m'; DIM='\033[2m'; BOLD='\033[1m'; NC='\033[0m'

info() { echo -e "${DIM}    $*${NC}"; }
ok()   { echo -e "    ${GREEN}✓${NC} $*"; }
warn() { echo -e "    ${YELLOW}!${NC} $*"; }
err()  { echo -e "    ${RED}✗${NC} $*" >&2; }

# ─── Deity metadata table ───────────────────────────────────────────────────
# Adding a new deity? Add a case below with:
#   display | realm directory (relative to $PANTHEON_ROOT) | one-line role
# Realm names contain apostrophes — bash function bodies handle those fine.

lookup_deity() {
  case "$1" in
    default)    echo "Hermetic_Demiurge|The Demiurge Singularity|Builder, infrastructure, creates & manages other deities" ;;
    dzambhala)  echo "Dzambhala|The Golden Pavilion of Dzambhala|Wealth, investment strategy, growth engineering" ;;
    thoth)      echo "Thoth|The Library of Thoth|Knowledge, memory, QMD search, documentation" ;;
    metis)      echo "Metis|The Inner Circle of Metis|Executive communications & organizational politics" ;;
    mahakala)   echo "Mahakala|The Vajra Fortress of Mahakala|Security, offensive testing, privacy, hardening" ;;
    hephaestus) echo "Hephaestus|The Forge of Hephaestus|Code refactoring, optimization, cleanup" ;;
    prometheus) echo "Prometheus|The Spark of Prometheus|Ventures, GTM, outreach, revenue" ;;
    saraswati)  echo "Saraswati|The Lotus Hall of Saraswati|Education, curriculum, pedagogy" ;;
    muse)       echo "Muse|The Mirror of the Muse|Media creation, generative images/video/audio" ;;
    tenjin)     echo "Tenjin|The Office of Tenjin|Office work, contracts, finances, scholarship" ;;
    *)          return 1 ;;
  esac
}

# ─── Args ───────────────────────────────────────────────────────────────────

if [ "$#" -ne 1 ]; then
  echo "usage: $(basename "$0") <profile-name>" >&2
  echo "       see config/deities.yml for the active roster" >&2
  exit 2
fi

PROFILE="$1"
if ! META="$(lookup_deity "$PROFILE")"; then
  err "unknown deity profile: $PROFILE"
  err "add a case to lookup_deity() in $(basename "$0")"
  exit 3
fi

DISPLAY="$(echo "$META" | awk -F'|' '{print $1}')"
REALM="$(echo "$META"   | awk -F'|' '{print $2}')"
ROLE="$(echo "$META"    | awk -F'|' '{print $3}')"

# Resolve profile dir (default vs named)
if [ "$PROFILE" = "default" ]; then
  PROFILE_DIR="$HERMES_HOME"
else
  PROFILE_DIR="$HERMES_HOME/profiles/$PROFILE"
fi

# ─── Preflight ──────────────────────────────────────────────────────────────

for f in config.yaml.template .env.template SOUL.md.template; do
  if [ ! -f "$TEMPLATES/$f" ]; then
    err "template missing: $TEMPLATES/$f"
    exit 4
  fi
done

# ─── Banner ─────────────────────────────────────────────────────────────────

echo ""
echo -e "  ${BOLD}[$PROFILE]${NC} $DISPLAY — $ROLE"
info "realm:   $REALM"
info "profile: $PROFILE_DIR"

# ─── Profile dir + cron ─────────────────────────────────────────────────────

if [ ! -d "$PROFILE_DIR" ]; then
  mkdir -p "$PROFILE_DIR"
  ok "created profile dir"
else
  info "profile dir exists"
fi

mkdir -p "$PROFILE_DIR/cron"

# ─── config.yaml ────────────────────────────────────────────────────────────

if [ ! -f "$PROFILE_DIR/config.yaml" ]; then
  cp "$TEMPLATES/config.yaml.template" "$PROFILE_DIR/config.yaml"
  ok "seeded config.yaml (edit model & provider before running gateway)"
else
  info "config.yaml exists — not modified"
fi

# ─── .env ───────────────────────────────────────────────────────────────────

if [ ! -f "$PROFILE_DIR/.env" ]; then
  cp "$TEMPLATES/.env.template" "$PROFILE_DIR/.env"
  chmod 600 "$PROFILE_DIR/.env"
  ok "seeded .env (PLACEHOLDERS — edit before running gateway)"
else
  info ".env exists — not modified"
fi

# ─── SOUL.md ────────────────────────────────────────────────────────────────
# Three states for an existing SOUL.md:
#
#   1. Has template placeholders (e.g. <DeityName>)   → unambiguous stock,
#                                                       upgrade from realm.
#   2. Custom content (no placeholders)               → user/hermes wrote it,
#                                                       NEVER overwrite.
#   3. Missing                                         → fresh seed.
#
# When upgrading or overwriting, the prior file is backed up to
# SOUL.md.bak.<timestamp> so nothing is destroyed silently.

REALM_SOUL="$PANTHEON_ROOT/$REALM/SOUL.md"
TEMPLATE_SOUL="$TEMPLATES/SOUL.md.template"

# Markers that identify our SOUL.md template — if any are present in the
# existing file, it has not been customized.
soul_has_placeholders() {
  grep -q '<DeityName>\|<one-line mythological identity>\|<one-line Pantheon role>' "$1" 2>/dev/null
}

if [ ! -f "$PROFILE_DIR/SOUL.md" ]; then
  # State 3 — fresh seed.
  if [ -f "$REALM_SOUL" ]; then
    cp "$REALM_SOUL" "$PROFILE_DIR/SOUL.md"
    ok "seeded SOUL.md from realm"
  else
    cp "$TEMPLATE_SOUL" "$PROFILE_DIR/SOUL.md"
    ok "seeded SOUL.md from template (customize for this deity)"
    warn "no realm SOUL.md at: $REALM_SOUL"
  fi
elif soul_has_placeholders "$PROFILE_DIR/SOUL.md"; then
  # State 1 — template placeholders detected, upgrade.
  if [ -f "$REALM_SOUL" ]; then
    backup="$PROFILE_DIR/SOUL.md.bak.$(date +%s)"
    mv "$PROFILE_DIR/SOUL.md" "$backup"
    cp "$REALM_SOUL" "$PROFILE_DIR/SOUL.md"
    ok "upgraded SOUL.md from realm (template backed up: $(basename "$backup"))"
  else
    info "SOUL.md still has placeholders, but no realm SOUL.md to upgrade from"
    warn "edit $PROFILE_DIR/SOUL.md manually, or add SOUL.md to $REALM/"
  fi
else
  # State 2 — custom content. Hands off.
  info "SOUL.md exists with custom content — not modified"
  if [ ! -f "$REALM_SOUL" ]; then
    warn "no realm SOUL.md for $DISPLAY — current persona may not match the deity archetype"
  fi
fi

# ─── Realm directory ───────────────────────────────────────────────────────

REALM_DIR="$PANTHEON_ROOT/$REALM"

if [ ! -d "$REALM_DIR" ]; then
  mkdir -p "$REALM_DIR"
  ok "created realm directory: $REALM"
else
  info "realm dir exists"
fi

echo ""
exit 0
