#!/bin/bash
# Pantheon Dashboard — stop the running instance.
set -uo pipefail
PORT="${PANTHEON_PORT:-8901}"
pids=$(lsof -iTCP:"$PORT" -sTCP:LISTEN -t 2>/dev/null || true)
if [ -n "$pids" ]; then
  echo "✓ stopping Pantheon dashboard (pid $pids)"
  # shellcheck disable=SC2086
  kill $pids 2>/dev/null || true
else
  echo "  no server running on port $PORT"
fi
