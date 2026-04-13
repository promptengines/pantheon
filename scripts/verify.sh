#!/bin/bash
# =============================================================================
# Pantheon — Post-Install Verification
# =============================================================================
# Runs a sequence of one-line PASS/FAIL checks suitable for human or agent
# consumption. Exit 0 if all checks pass, 1 otherwise.
#
# Intentionally cheap — no gateway starts, no network calls, no daemons.
# This is a "did install.sh wire things up correctly?" smoke test.
#
# Usage:
#   bash scripts/verify.sh                        # all checks
#   bash scripts/verify.sh --quiet                # only print failures
#   PANTHEON_ROOT=/path bash scripts/verify.sh    # custom root
# =============================================================================

set -uo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PANTHEON_ROOT="${PANTHEON_ROOT:-$(cd "$SCRIPT_DIR/.." && pwd)}"
HERMES_HOME="${HERMES_HOME:-$HOME/.hermes}"

QUIET=0
for arg in "$@"; do
  [ "$arg" = "--quiet" ] && QUIET=1
done

RED='\033[0;31m'; GREEN='\033[0;32m'; YELLOW='\033[1;33m'; DIM='\033[2m'; BOLD='\033[1m'; NC='\033[0m'

PASS=0; FAIL=0; WARN=0

pass() { [ "$QUIET" = "1" ] || echo -e "  ${GREEN}✓${NC} $*"; PASS=$((PASS+1)); }
fail() { echo -e "  ${RED}✗${NC} $*"; FAIL=$((FAIL+1)); }
warn() { [ "$QUIET" = "1" ] || echo -e "  ${YELLOW}!${NC} $*"; WARN=$((WARN+1)); }
note() { [ "$QUIET" = "1" ] || echo -e "    ${DIM}$*${NC}"; }
hdr()  { [ "$QUIET" = "1" ] || echo -e "\n${BOLD}── $* ──${NC}"; }

# ─── 1. Prereqs ─────────────────────────────────────────────────────────────

hdr "Prerequisites"

if command -v python3 >/dev/null 2>&1; then
  pass "python3 installed ($(python3 --version 2>&1))"
else
  fail "python3 not found"
fi

if command -v hermes >/dev/null 2>&1; then
  pass "hermes CLI on PATH"
elif [ -x "$HOME/.local/bin/hermes" ]; then
  pass "hermes CLI at ~/.local/bin/hermes"
  warn "hermes not on PATH — add ~/.local/bin to PATH for convenience"
else
  fail "hermes CLI not found — install from github.com/NousResearch/hermes-agent"
fi

if command -v docker >/dev/null 2>&1; then
  pass "docker installed"
else
  warn "docker not installed — Deities will run without sandboxing"
fi

# ─── 2. Repo layout ─────────────────────────────────────────────────────────

hdr "Repo layout"

for f in monad.md pantheon.md Roster.md Realms.md AGENTS.md OVERSEER.md \
         model-policy.md deity-setup.md templates/.env.template \
         templates/config.yaml.template templates/SOUL.md.template \
         scripts/provision-deity.sh config/deities.yml \
         dashboards/pantheon/serve.py dashboards/pantheon/run.sh; do
  if [ -e "$PANTHEON_ROOT/$f" ]; then
    pass "$f"
  else
    fail "missing: $f"
  fi
done

# ─── 3. Hermes home ─────────────────────────────────────────────────────────

hdr "Hermes home ($HERMES_HOME)"

if [ -d "$HERMES_HOME" ]; then
  pass "$HERMES_HOME exists"
else
  fail "$HERMES_HOME missing — run 'hermes setup' or install.sh"
fi

if [ -f "$HERMES_HOME/config.yaml" ]; then
  pass "default profile config.yaml"
else
  fail "default profile config.yaml missing"
fi

if [ -f "$HERMES_HOME/.env" ]; then
  pass "default profile .env present"
  if grep -q '<your-api-key>\|<your-bot-token>\|<absolute-' "$HERMES_HOME/.env" 2>/dev/null; then
    warn "default .env still contains <placeholder> values — fill them in before running the gateway"
  fi
else
  fail "default profile .env missing"
fi

# ─── 4. Provisioned deities ─────────────────────────────────────────────────

hdr "Provisioned deities"

# Parse config/deities.yml — the `provision:` list.
active_deities=$(awk '
  /^provision:/ { in_list=1; next }
  in_list && /^  - / {
    line=$0
    sub(/^  - */, "", line)
    sub(/[ \t]+#.*/, "", line)
    sub(/[ \t]+$/, "", line)
    if (line != "") print line
    next
  }
  in_list && /^[^ #]/ { in_list=0 }
' "$PANTHEON_ROOT/config/deities.yml" 2>/dev/null || true)

if [ -z "$active_deities" ]; then
  warn "no deities listed in config/deities.yml"
else
  for deity in $active_deities; do
    if [ "$deity" = "default" ]; then
      pdir="$HERMES_HOME"
    else
      pdir="$HERMES_HOME/profiles/$deity"
    fi
    if [ -d "$pdir" ] && [ -f "$pdir/config.yaml" ] && [ -f "$pdir/.env" ]; then
      pass "$deity provisioned"
    else
      fail "$deity incomplete — re-run: bash scripts/provision-deity.sh $deity"
    fi
  done
fi

# ─── 5. Realm folders ───────────────────────────────────────────────────────

hdr "Realm folders"

for realm in \
  "The Demiurge Singularity" \
  "The Golden Pavilion of Dzambhala" \
  "The Library of Thoth" \
  "The Inner Circle of Metis" \
  "The Vajra Fortress of Mahakala" \
  "The Forge of Hephaestus" \
  "The Spark of Prometheus" \
  "The Lotus Hall of Saraswati" \
  "The Mirror of the Muse" \
  "The Office of Tenjin"; do
  if [ -d "$PANTHEON_ROOT/$realm" ]; then
    pass "$realm"
  else
    warn "$realm missing (fine if you haven't provisioned that deity yet)"
  fi
done

# ─── 6. Dashboard deps ──────────────────────────────────────────────────────

hdr "Dashboard"

if python3 -c 'import fastapi, uvicorn, pydantic' 2>/dev/null; then
  pass "fastapi / uvicorn / pydantic importable"
else
  warn "dashboard deps not installed — run.sh will install on first launch"
fi

# ─── 7. Scrub check (data leakage guard) ────────────────────────────────────

hdr "Data scrub"

if [ -x "$PANTHEON_ROOT/scripts/scrub-check.sh" ] || [ -f "$PANTHEON_ROOT/scripts/scrub-check.sh" ]; then
  if bash "$PANTHEON_ROOT/scripts/scrub-check.sh" >/dev/null 2>&1; then
    pass "no personal-data patterns detected in repo"
  else
    fail "scrub-check.sh flagged personal data — run manually for details"
  fi
else
  warn "scrub-check.sh not present"
fi

# ─── Summary ────────────────────────────────────────────────────────────────

echo ""
if [ "$FAIL" -gt 0 ]; then
  echo -e "${RED}${BOLD}✗ Pantheon verification FAILED${NC}  —  $PASS passed, $WARN warnings, $FAIL failures"
  exit 1
fi

if [ "$WARN" -gt 0 ]; then
  echo -e "${YELLOW}${BOLD}⚠ Pantheon verification OK with warnings${NC}  —  $PASS passed, $WARN warnings"
  exit 0
fi

echo -e "${GREEN}${BOLD}✓ Pantheon verification passed${NC}  —  $PASS checks"
exit 0
