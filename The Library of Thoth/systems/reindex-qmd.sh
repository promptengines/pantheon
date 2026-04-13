#!/usr/bin/env bash
# reindex-qmd.sh — Re-embed all QMD collections
# Location: $PANTHEON_ROOT/The Library of Thoth/systems/reindex-qmd.sh
# Run from: inside Docker container (Thoth) or host
#
# Thoth is responsible for triggering re-indexes. This includes:
# - After a new Deity is provisioned
# - After significant documentation additions or changes
# - As part of the weekly operating review
# - After any major decision or strategy document is added
#
# Usage:
#   ./reindex-qmd.sh          # incremental (only new/changed content)
#   ./reindex-qmd.sh --force  # full re-embed (clears all vectors first)

set -euo pipefail

PANTHEON_ROOT="${PANTHEON_ROOT:-$(cd "$(dirname "$0")/../../.." && pwd)}"
QMD="${QMD_BIN:-qmd}"

# Detect architecture — macOS arm64 needs arch prefix for native modules
if [[ "$(uname -s)" == "Darwin" ]] && [[ "$(uname -m)" == "arm64" ]]; then
    QMD="arch -arm64 ${QMD_BIN:-$HOME/.npm-global/bin/qmd}"
fi

FORCE=""
if [[ "${1:-}" == "--force" ]]; then
    FORCE="--force"
    echo "Mode: full re-embed (clearing all vectors)"
else
    echo "Mode: incremental (new/changed content only)"
fi

echo "QMD binary: $QMD"
echo "Pantheon root: $PANTHEON_ROOT"
echo ""

echo "=== Collections ==="
$QMD collection list
echo ""

echo "=== Embedding ==="
cd "$PANTHEON_ROOT" && $QMD embed $FORCE

echo ""
echo "=== Done ==="
$QMD collection list
