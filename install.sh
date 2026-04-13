#!/bin/bash
# =============================================================================
# Pantheon — Installer
# =============================================================================
# One-command bootstrap for a fresh Pantheon deployment.
#
# What it does (in order):
#   1. Resolve PANTHEON_ROOT = this repo's directory; export it.
#   2. Verify prerequisites (python3, hermes CLI, docker-optional).
#   3. Ensure $HERMES_HOME exists (prompts to run `hermes setup` if missing).
#   4. Seed $HERMES_HOME/.env + config.yaml from templates (only if missing).
#   5. Read config/deities.yml and provision each listed deity.
#   6. Run verify.sh to confirm everything wired up.
#   7. Offer to launch the dashboard.
#
# This script is idempotent. Running it twice is safe — it never overwrites
# existing config.yaml or .env files, and never modifies secrets you've
# already filled in.
#
# Usage:
#   bash install.sh                 # interactive (asks to launch dashboard)
#   bash install.sh --no-dashboard  # don't offer dashboard launch
#   bash install.sh --verify-only   # skip provisioning; run verify.sh
#   bash install.sh --help
#
# Environment (all optional):
#   HERMES_HOME      default $HOME/.hermes
#   PANTHEON_ROOT    default = this repo (auto-detected)
#
# Exit codes:
#   0  success
#   1  verify.sh reported failures
#   2  usage / CLI argument error
#   3  missing prerequisite (python3 or hermes)
#   4  $HERMES_HOME not initialized and user declined to run `hermes setup`
# =============================================================================

set -uo pipefail

# ─── Setup ──────────────────────────────────────────────────────────────────

PANTHEON_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
export PANTHEON_ROOT
HERMES_HOME="${HERMES_HOME:-$HOME/.hermes}"
export HERMES_HOME
TEMPLATES="$PANTHEON_ROOT/templates"
CONFIG="$PANTHEON_ROOT/config/deities.yml"

RED='\033[0;31m'; GREEN='\033[0;32m'; YELLOW='\033[1;33m'; BLUE='\033[0;34m'
BOLD='\033[1m'; DIM='\033[2m'; NC='\033[0m'

OFFER_DASHBOARD=1
VERIFY_ONLY=0

for arg in "$@"; do
  case "$arg" in
    --no-dashboard) OFFER_DASHBOARD=0 ;;
    --verify-only)  VERIFY_ONLY=1 ;;
    -h|--help)
      sed -n '3,30p' "$0" | sed 's/^# \{0,1\}//'
      exit 0
      ;;
    *)
      echo "unknown argument: $arg" >&2
      echo "try: bash install.sh --help" >&2
      exit 2
      ;;
  esac
done

ok()   { echo -e "  ${GREEN}✓${NC} $*"; }
warn() { echo -e "  ${YELLOW}!${NC} $*"; }
err()  { echo -e "  ${RED}✗${NC} $*" >&2; }
info() { echo -e "  ${DIM}$*${NC}"; }
hdr()  { echo -e "\n${BOLD}── $* ──${NC}"; }
big()  { echo -e "\n${BLUE}${BOLD}$*${NC}\n"; }

# Interactive prompt when stdin is a TTY, non-interactive otherwise.
# $1 prompt  $2 default (Y or N)  -> echoes y or n
ask_yn() {
  local prompt="$1" default="$2" reply
  if [ ! -t 0 ]; then
    echo "$default" | tr '[:upper:]' '[:lower:]'
    return
  fi
  local hint="[Y/n]"; [ "$default" = "N" ] && hint="[y/N]"
  read -r -p "  $prompt $hint " reply
  reply="${reply:-$default}"
  echo "$reply" | tr '[:upper:]' '[:lower:]'
}

big "Pantheon Installer"
info "repo:         $PANTHEON_ROOT"
info "hermes home:  $HERMES_HOME"

# ─── 1. Prerequisites ──────────────────────────────────────────────────────

hdr "Checking prerequisites"

missing=0

if command -v python3 >/dev/null 2>&1; then
  ok "python3 ($(python3 --version 2>&1))"
else
  err "python3 not found — install Python 3.9+ and re-run"
  missing=1
fi

if command -v hermes >/dev/null 2>&1; then
  ok "hermes CLI on PATH"
elif [ -x "$HOME/.local/bin/hermes" ]; then
  ok "hermes CLI at ~/.local/bin/hermes"
  warn "consider adding ~/.local/bin to PATH"
else
  err "hermes CLI not found"
  err "install Hermes first: https://github.com/NousResearch/hermes-agent"
  missing=1
fi

if command -v docker >/dev/null 2>&1; then
  ok "docker installed"
else
  warn "docker not installed — deities will run without sandboxing (still works)"
fi

if [ "$missing" -eq 1 ]; then
  echo ""
  err "missing prerequisites — resolve the above and re-run install.sh"
  exit 3
fi

# Fast path: verify-only
if [ "$VERIFY_ONLY" = "1" ]; then
  bash "$PANTHEON_ROOT/scripts/verify.sh"
  exit $?
fi

# ─── 2. Hermes home ────────────────────────────────────────────────────────

hdr "Hermes home"

if [ ! -d "$HERMES_HOME" ]; then
  warn "$HERMES_HOME does not exist"
  info "Hermes needs to be initialized (one-time setup)."
  info "Run this, then re-run install.sh:"
  echo ""
  echo -e "    ${BOLD}hermes setup${NC}"
  echo ""
  reply=$(ask_yn "Run \`hermes setup\` now?" "Y")
  if [ "$reply" = "y" ] || [ "$reply" = "yes" ]; then
    hermes setup || {
      err "hermes setup failed — see above, resolve, and re-run install.sh"
      exit 4
    }
  else
    err "Aborting — run \`hermes setup\` manually, then re-run install.sh"
    exit 4
  fi
fi

ok "$HERMES_HOME exists"

# ─── 3. Seed default profile from templates ────────────────────────────────

hdr "Default profile (Hermetic_Demiurge)"

bash "$PANTHEON_ROOT/scripts/provision-deity.sh" default

# ─── 4. Provision other deities ────────────────────────────────────────────

if [ ! -f "$CONFIG" ]; then
  err "config/deities.yml not found at $CONFIG"
  exit 1
fi

# Parse the `provision:` list from deities.yml — skip commented entries.
deities=$(awk '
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
' "$CONFIG")

hdr "Provisioning deities"

count=0
for deity in $deities; do
  [ "$deity" = "default" ] && continue  # already done above
  bash "$PANTHEON_ROOT/scripts/provision-deity.sh" "$deity" || {
    err "failed to provision $deity"
    err "fix the issue and re-run: bash scripts/provision-deity.sh $deity"
    exit 1
  }
  count=$((count + 1))
done

if [ "$count" -eq 0 ]; then
  info "(only H_D provisioned — uncomment deities in config/deities.yml to add more)"
fi

# ─── 5. Verify ──────────────────────────────────────────────────────────────

hdr "Verifying installation"

if ! bash "$PANTHEON_ROOT/scripts/verify.sh"; then
  echo ""
  err "verification failed — see failures above"
  err "common next steps:"
  err "  • edit $HERMES_HOME/.env to replace <placeholder> values"
  err "  • edit $HERMES_HOME/config.yaml to set model/provider"
  err "  • for named profiles: edit $HERMES_HOME/profiles/<name>/.env"
  exit 1
fi

# ─── 6. Next-step hints ─────────────────────────────────────────────────────

big "Pantheon installed."

echo -e "${BOLD}Next steps${NC}\n"

echo "  1. Fill in real values in the seeded .env files:"
echo "     • $HERMES_HOME/.env                 (H_D keys, default model)"
echo "     • $HERMES_HOME/profiles/<name>/.env (per-deity bot tokens)"
echo ""
echo "  2. Edit $HERMES_HOME/config.yaml to set model and provider."
echo "     See model-policy.md for current recommendations."
echo ""
echo "  3. Start the default gateway:"
echo "       hermes gateway"
echo ""
echo "  4. Start a named deity gateway:"
echo "       hermes gateway --profile <name> &"
echo ""
echo "  5. Read SETUP.md for deeper operational guidance."
echo ""

# ─── 7. Dashboard ──────────────────────────────────────────────────────────

if [ "$OFFER_DASHBOARD" = "1" ]; then
  reply=$(ask_yn "Launch the Pantheon dashboard now?" "Y")
  if [ "$reply" = "y" ] || [ "$reply" = "yes" ]; then
    bash "$PANTHEON_ROOT/dashboards/pantheon/run.sh"
  else
    info "Launch later with: bash dashboards/pantheon/run.sh"
  fi
fi

exit 0
