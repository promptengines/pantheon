#!/bin/bash
# =============================================================================
# Pantheon — Hermes Agent Status Check
# =============================================================================
# Checks the health of your Pantheon deployment: gateways, Docker, config,
# identity, memory, git auth, Telegram, portal, and volume mounts.
#
# Usage:
#   bash scripts/hermes-status-check.sh
#
# Adapt the script to your environment if needed (paths, profile names, etc.).
# =============================================================================

set -euo pipefail

HERMES_HOME="${HERMES_HOME:-$HOME/.hermes}"
PANTHEON_ROOT="${PANTHEON_ROOT:-$HOME/Pantheon}"
PORTAL="$PANTHEON_ROOT/portal"
RED='\033[0;31m'; GREEN='\033[0;32m'; YELLOW='\033[1;33m'; NC='\033[0m'

pass() { echo -e "  ${GREEN}✓${NC} $1"; }
fail() { echo -e "  ${RED}✗${NC} $1"; FAILURES=$((FAILURES + 1)); }
warn() { echo -e "  ${YELLOW}!${NC} $1"; }

FAILURES=0

# ─── Read model from config ────────────────────────────────────────────────
# Config may use nested format (model:\n  default: <id>) or flat format
# (model: <id>). This function handles both.

read_model() {
    local config_file="$1"
    if [ ! -f "$config_file" ]; then
        echo "?"
        return
    fi
    # Try nested format first: look for indented "default:" under "model:"
    local nested_model
    nested_model=$(awk '/^model:/{found=1; next} found && /^[[:space:]]*default:/{gsub(/^[[:space:]]*default:[[:space:]]*/, ""); print; exit}' "$config_file" 2>/dev/null || true)
    if [ -n "$nested_model" ]; then
        echo "$nested_model"
        return
    fi
    # Fall back to flat format
    grep "^model:" "$config_file" 2>/dev/null | awk '{print $2}' || echo "?"
}

echo ""
echo "========================================"
echo "  HERMES AGENT STATUS CHECK"
echo "  $(date '+%Y-%m-%d %H:%M:%S')"
echo "========================================"

# 1. Gateway process
echo ""
echo "── Gateway ──"
GW_PID=$(pgrep -f "hermes.*gateway" 2>/dev/null || true)
if [ -n "$GW_PID" ]; then
    GW_UPTIME=$(ps -p "$GW_PID" -o etime= 2>/dev/null | xargs)
    GW_MEM=$(ps -p "$GW_PID" -o rss= 2>/dev/null | awk '{printf "%.0f MB", $1/1024}')
    pass "Gateway running (PID $GW_PID, uptime $GW_UPTIME, $GW_MEM)"
else
    fail "Gateway NOT running"
fi

# 2. Docker daemon
echo ""
echo "── Docker ──"
if docker info >/dev/null 2>&1; then
    pass "Docker daemon running"
else
    fail "Docker daemon not accessible"
fi

CONTAINERS=$(docker ps --format '{{.Names}}' 2>/dev/null | grep -c "minisweagent" || true)
if [ "$CONTAINERS" -gt 0 ]; then
    pass "$CONTAINERS active container(s)"
else
    warn "No active containers (normal if agent is idle)"
fi

# 3. Config
echo ""
echo "── Config ──"
if [ -f "$HERMES_HOME/config.yaml" ]; then
    MODEL=$(read_model "$HERMES_HOME/config.yaml")
    BACKEND=$(grep "backend:" "$HERMES_HOME/config.yaml" | head -1 | awk '{print $2}')
    pass "Config loaded (model: $MODEL, backend: $BACKEND)"
else
    fail "config.yaml not found"
fi

if [ -f "$HERMES_HOME/.env" ]; then
    if grep -q "OPENROUTER_API_KEY=" "$HERMES_HOME/.env" 2>/dev/null; then
        pass "OpenRouter API key configured"
    else
        warn "OpenRouter API key missing from .env (may use a different provider)"
    fi
else
    fail ".env not found"
fi

# Timeout check
CFG_TIMEOUT=$(grep "timeout:" "$HERMES_HOME/config.yaml" | head -1 | awk '{print $2}' 2>/dev/null || echo "?")
ENV_TIMEOUT=$(grep "TERMINAL_TIMEOUT=" "$HERMES_HOME/.env" 2>/dev/null | head -1 | cut -d= -f2 || echo "?")
if [ "$CFG_TIMEOUT" != "$ENV_TIMEOUT" ] && [ "$ENV_TIMEOUT" != "?" ]; then
    warn "Timeout mismatch: config.yaml=$CFG_TIMEOUT, .env=$ENV_TIMEOUT (lower value wins)"
else
    pass "Timeout consistent: ${CFG_TIMEOUT}s"
fi

# 4. SOUL.md
echo ""
echo "── Identity ──"
if [ -f "$HERMES_HOME/SOUL.md" ]; then
    IDENTITY=$(head -3 "$HERMES_HOME/SOUL.md" | grep -o '\*\*[^*]*\*\*' | head -1 | tr -d '*')
    pass "SOUL.md loaded (${IDENTITY:-unknown identity})"
else
    warn "No SOUL.md — agent uses default personality"
fi

# 5. Memory
echo ""
echo "── Memory ──"
if [ -f "$HERMES_HOME/memories/MEMORY.md" ]; then
    MEM_LINES=$(wc -l < "$HERMES_HOME/memories/MEMORY.md" | tr -d ' ')
    MEM_BYTES=$(wc -c < "$HERMES_HOME/memories/MEMORY.md" | tr -d ' ')
    pass "MEMORY.md: $MEM_LINES lines, $MEM_BYTES bytes"
else
    warn "No MEMORY.md — agent has no persistent memory"
fi

if [ -f "$HERMES_HOME/memories/USER.md" ]; then
    pass "USER.md exists"
else
    warn "No USER.md — agent has no user profile"
fi

# 6. Git credentials
echo ""
echo "── Git Auth ──"
CRED_FILE="$HERMES_HOME/git/.git-credentials"
if [ -f "$CRED_FILE" ]; then
    CRED_COUNT=$(wc -l < "$CRED_FILE" | tr -d ' ')
    pass "$CRED_COUNT credential(s) in .git-credentials"
else
    warn ".git-credentials not found (not required if not using git)"
fi

if [ -f "$HERMES_HOME/git/.gitconfig" ]; then
    GIT_USER=$(grep "name = " "$HERMES_HOME/git/.gitconfig" | awk '{print $3}')
    pass ".gitconfig (user: $GIT_USER)"
else
    warn ".gitconfig not found"
fi

# 7. Telegram bot
echo ""
echo "── Telegram ──"
BOT_TOKEN=$(grep "TELEGRAM_BOT_TOKEN=" "$HERMES_HOME/.env" 2>/dev/null | cut -d= -f2)
if [ -n "$BOT_TOKEN" ]; then
    BOT_RESPONSE=$(curl -s "https://api.telegram.org/bot${BOT_TOKEN}/getMe" 2>/dev/null)
    BOT_OK=$(echo "$BOT_RESPONSE" | python3 -c "import sys,json; print(json.load(sys.stdin).get('ok', False))" 2>/dev/null || echo "False")
    if [ "$BOT_OK" = "True" ]; then
        BOT_USERNAME=$(echo "$BOT_RESPONSE" | python3 -c "import sys,json; print(json.load(sys.stdin)['result']['username'])" 2>/dev/null)
        pass "Bot @${BOT_USERNAME} is reachable"
    else
        fail "Bot token invalid or Telegram API unreachable"
    fi
else
    fail "TELEGRAM_BOT_TOKEN not set in .env"
fi

# 8. Portal
echo ""
echo "── Portal ──"
if [ -d "$PORTAL" ]; then
    PORTAL_FILES=$(find "$PORTAL" -type f 2>/dev/null | wc -l | tr -d ' ')
    pass "Portal: $PORTAL_FILES files on host"
else
    warn "Portal directory not found at $PORTAL (create it if needed)"
fi

# 9. Volume mounts
echo ""
echo "── Volume Mounts ──"
VOLS=$(grep "TERMINAL_DOCKER_VOLUMES=" "$HERMES_HOME/.env" 2>/dev/null | cut -d= -f2-)
if [ -n "$VOLS" ]; then
    pass "TERMINAL_DOCKER_VOLUMES configured"
    echo "       $VOLS"
else
    fail "TERMINAL_DOCKER_VOLUMES not set"
fi

# 10. PANTHEON_ROOT
echo ""
echo "── Pantheon Root ──"
if [ -d "$PANTHEON_ROOT" ]; then
    pass "PANTHEON_ROOT exists: $PANTHEON_ROOT"
else
    fail "PANTHEON_ROOT not found: $PANTHEON_ROOT"
fi

# Summary
echo ""
echo "========================================"
if [ "$FAILURES" -eq 0 ]; then
    echo -e "  ${GREEN}ALL CHECKS PASSED${NC}"
else
    echo -e "  ${RED}$FAILURES CHECK(S) FAILED${NC}"
fi
echo "========================================"
echo ""
