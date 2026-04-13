#!/bin/bash
# Pantheon Dashboard — restart a gateway (one profile or all).
#
# Uses the gateway binary's official `gateway stop` subcommand (handles
# SIGTERM, waits for clean exit, escalates to SIGKILL if needed, unloads
# the launchd service) instead of a raw `pkill`. Then clears the stale
# gateway.pid lock file before starting so the new gateway doesn't refuse
# to start with "Another gateway instance is already running".
#
# Usage: restart-gateway.sh <profile|all>
#   profile   "default" for H_D, named profile for others, "all" for every
#             gateway.
#
# Emits JSON: {"ok": true, "profile": "...", "pid": <new_pid>, "log": "..."}

set -o pipefail
# Note: bash 3.2 (macOS default) can't safely expand empty arrays under `-u`,
# so we leave nounset off. Individual critical vars are guarded below.

if [ "$#" -ne 1 ]; then
  printf '{"ok":false,"error":"usage: restart-gateway.sh <profile|all>"}\n'
  exit 2
fi

TARGET="$1"
HERMES_BIN="${HERMES_BIN:-$HOME/.local/bin/hermes}"
LOG_DIR="${PANTHEON_LOG_DIR:-/tmp}"

if [ ! -x "$HERMES_BIN" ] && [ ! -f "$HERMES_BIN" ]; then
  printf '{"ok":false,"error":"hermes binary not found at %s"}\n' "$HERMES_BIN"
  exit 1
fi

# Resolve stop-args / start-args / pid-file / log path for a single target.
resolve_paths() {
  local profile="$1"
  if [ "$profile" = "default" ]; then
    PID_DIR="$HOME/.hermes"
    LOG="$LOG_DIR/hermes-gw-default.log"
    STOP_ARGS=()
    START_ARGS=()
  else
    PID_DIR="$HOME/.hermes/profiles/$profile"
    LOG="$LOG_DIR/hermes-gw-$profile.log"
    STOP_ARGS=(--profile "$profile")
    START_ARGS=(--profile "$profile")
  fi
}

stop_one() {
  local profile="$1"
  resolve_paths "$profile"

  # Gateway's own stop — cleanest shutdown path.
  "$HERMES_BIN" gateway stop "${STOP_ARGS[@]}" > /dev/null 2>&1 || true
  sleep 1

  # Belt-and-suspenders pkill for any straggler.
  if [ "$profile" = "default" ]; then
    local stragglers
    stragglers=$(ps -ax -o pid=,args= \
      | awk '/hermes gateway/ && !/--profile/ {print $1}')
    [ -n "$stragglers" ] && echo "$stragglers" | xargs kill 2>/dev/null || true
  else
    pkill -f "hermes gateway --profile $profile( |$)" 2>/dev/null || true
  fi
  sleep 1

  # Wipe stale lock. Gateway refuses startup if this file points at a PID
  # it still considers alive.
  rm -f "$PID_DIR/gateway.pid"
}

start_one() {
  local profile="$1"
  resolve_paths "$profile"
  nohup "$HERMES_BIN" gateway "${START_ARGS[@]}" > "$LOG" 2>&1 &
  local pid=$!
  disown "$pid" 2>/dev/null || true
  echo "$pid"
}

restart_one() {
  local profile="$1"
  stop_one "$profile"
  local pid
  pid=$(start_one "$profile")

  # Wait up to 6s for the gateway to prove it's alive.
  for _ in $(seq 1 12); do
    sleep 0.5
    if ! kill -0 "$pid" 2>/dev/null; then
      local tail_msg
      tail_msg=$(tail -3 "$LOG" 2>/dev/null | tr '\n' ' ' | sed 's/"/\\"/g')
      printf '{"ok":false,"profile":"%s","pid":%s,"error":"gateway exited within startup window","log":"%s","log_tail":"%s"}\n' \
        "$profile" "$pid" "$LOG" "$tail_msg"
      return 1
    fi
  done

  printf '{"ok":true,"profile":"%s","pid":%s,"log":"%s"}\n' "$profile" "$pid" "$LOG"
  return 0
}

# ─── Dispatch ────────────────────────────────────────────────────────────

if [ "$TARGET" = "all" ]; then
  declare -a STARTED=()
  declare -a FAILED=()

  if [ -f "$HOME/.hermes/config.yaml" ]; then
    stop_one "default"
    pid=$(start_one "default")
    sleep 3
    if kill -0 "$pid" 2>/dev/null; then STARTED+=("default:$pid"); else FAILED+=("default"); fi
  fi

  for dir in "$HOME"/.hermes/profiles/*/; do
    [ -d "$dir" ] || continue
    name=$(basename "$dir")
    [ -f "$dir/config.yaml" ] || continue
    # Only start profiles with a real Telegram bot token — others stay Dormant.
    if grep -q '^TELEGRAM_BOT_TOKEN=..*' "$dir/.env" 2>/dev/null; then
      stop_one "$name"
      pid=$(start_one "$name")
      sleep 3
      if kill -0 "$pid" 2>/dev/null; then STARTED+=("$name:$pid"); else FAILED+=("$name"); fi
    fi
  done

  printf '{"ok":true,"target":"all","started":['
  first=1
  for s in "${STARTED[@]}"; do
    name="${s%%:*}"; pid="${s##*:}"
    [ $first -eq 1 ] || printf ','
    printf '{"profile":"%s","pid":%s}' "$name" "$pid"
    first=0
  done
  printf '],"failed":['
  first=1
  for name in "${FAILED[@]}"; do
    [ $first -eq 1 ] || printf ','
    printf '"%s"' "$name"
    first=0
  done
  printf ']}\n'
  exit 0
fi

restart_one "$TARGET"
