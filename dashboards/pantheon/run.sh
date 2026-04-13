#!/bin/bash
# Pantheon Dashboard — one-command launcher.
#
# Usage:
#   bash dashboards/pantheon/run.sh          # default port 8901
#   PANTHEON_PORT=9100 bash run.sh           # override port
#
# Stops any existing instance on the port, ensures FastAPI/uvicorn are
# installed (one-time), starts serve.py in the background, waits for
# healthcheck, opens the browser, prints how to stop.

set -euo pipefail

DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PORT="${PANTHEON_PORT:-8901}"
LOG="/tmp/pantheon-dash.log"

bold()  { printf "\033[1m%s\033[0m\n" "$1"; }
green() { printf "\033[0;32m%s\033[0m\n" "$1"; }
dim()   { printf "\033[2m%s\033[0m\n" "$1"; }

bold "◆ Pantheon Dashboard"
dim  "  port $PORT · dir $DIR"

# 1. Kill any existing instance on the port.
existing_pids=$(lsof -iTCP:"$PORT" -sTCP:LISTEN -t 2>/dev/null || true)
if [ -n "$existing_pids" ]; then
  dim "  stopping existing instance (pid $existing_pids)…"
  # shellcheck disable=SC2086
  kill $existing_pids 2>/dev/null || true
  sleep 1
fi

# 2. Install deps if missing (one-time; runs in <5s from a fresh venv).
if ! python3 -c 'import fastapi, uvicorn, pydantic' 2>/dev/null; then
  bold "  installing FastAPI + uvicorn (one-time)…"
  python3 -m pip install --user --quiet fastapi uvicorn pydantic
fi

# 3. Start server in background.
cd "$DIR"
nohup python3 serve.py "$PORT" > "$LOG" 2>&1 &
SERVER_PID=$!
disown "$SERVER_PID" 2>/dev/null || true

# 4. Wait for healthcheck (max ~10s).
for _ in $(seq 1 20); do
  if curl -s -o /dev/null -w "%{http_code}" "http://127.0.0.1:$PORT/api/status" 2>/dev/null | grep -q 200; then
    green "  ✓ Ready at http://localhost:$PORT"
    echo ""
    dim "  pid:   $SERVER_PID"
    dim "  log:   $LOG"
    dim "  stop:  bash $DIR/stop.sh     (or: kill $SERVER_PID)"
    echo ""
    # Open in default browser (macOS).
    if [ "$(uname)" = "Darwin" ] && command -v open >/dev/null 2>&1; then
      open "http://localhost:$PORT"
    fi
    exit 0
  fi
  sleep 0.5
done

echo "  ✗ server didn't respond in ~10s — check $LOG"
tail -20 "$LOG" 2>/dev/null
exit 1
