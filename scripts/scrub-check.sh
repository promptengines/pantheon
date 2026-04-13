#!/bin/bash
# =============================================================================
# Pantheon — Personal Data Scrub Check
# =============================================================================
# Searches the Pantheon repo for known personal data patterns AND for common
# secret formats (API keys, bot tokens, JWTs, private keys). Also catches the
# subtle failure mode of files that are tracked by git despite being listed
# in .gitignore (which previously masked a leak in `.factory/`).
#
# Returns exit code 1 if any matches are found (data scrub failed).
# Returns exit code 0 if no matches are found (data scrub passed).
#
# Usage:
#   bash scripts/scrub-check.sh
#
# Personal-data patterns are base64-encoded so this script itself does not
# store the raw values. Secret patterns are inline because they are generic
# regex shapes (sk-..., ghp_..., bot<digits>:..., etc.), not specific values.
# =============================================================================

set -e

PANTHEON_ROOT="${PANTHEON_ROOT:-$(cd "$(dirname "$0")/.." && pwd)}"

FAILED=0

# ─── Personal data (base64-encoded so this file holds no literal PD) ────────
P1=$(echo 'NTY5MjMyNzk1Ng==' | base64 -d)       # Telegram user ID
P2=$(echo 'QER6YW1iaGFsYV9kYWthX2JvdA==' | base64 -d)  # Bot handle 1
P3=$(echo 'QFRob3RoX2Rha2FfYm90' | base64 -d)    # Bot handle 2
P4=$(echo 'QE1ldGlzX2JvdA==' | base64 -d)         # Bot handle 3
P5=$(echo 'L1VzZXJzL2FkaWxpc2xhbQ==' | base64 -d)  # Personal Mac home path
P6=$(echo 'RGVza3RvcC9IZXJtZXM=' | base64 -d)     # Personal workspace
P7=$(echo 'YWlrYWl6ZW4=' | base64 -d)             # Personal GitHub username (NOT the public org)
# Note: the bare word for the public org name is intentionally allowed —
# it appears in the canonical clone URL (github.com/<org>/pantheon). Personal
# email/domain forms of the same word are still flagged via P9.
P9=$(echo 'cHJvbXB0ZW5naW5lcy5jb218cHJvbXB0ZW5naW5lc0BnbWFpbHxhZGlsQA==' | base64 -d)  # Personal emails / domains

# Ripgrep respects .gitignore by default — anything gitignored will be skipped,
# which is what we want (we only care about files that would actually ship).
# We exclude .git internals and this script itself; nothing else.
RG_FLAGS=(--hidden --glob '!.git' --glob '!scripts/scrub-check.sh')

# ─── Personal data scan ─────────────────────────────────────────────────────
rg -l "$P1" "$PANTHEON_ROOT/" "${RG_FLAGS[@]}" && FAILED=1 || true
rg -l "${P2}|${P3}|${P4}" "$PANTHEON_ROOT/" "${RG_FLAGS[@]}" && FAILED=1 || true
rg -l "$P5" "$PANTHEON_ROOT/" "${RG_FLAGS[@]}" && FAILED=1 || true
rg -l "$P6" "$PANTHEON_ROOT/" "${RG_FLAGS[@]}" && FAILED=1 || true
rg -l "$P7" "$PANTHEON_ROOT/" "${RG_FLAGS[@]}" && FAILED=1 || true
rg -l "$P9" "$PANTHEON_ROOT/" "${RG_FLAGS[@]}" && FAILED=1 || true
rg -l 'bot\d{9,}:[a-zA-Z0-9_-]{30,}' "$PANTHEON_ROOT/" "${RG_FLAGS[@]}" && FAILED=1 || true
rg -l '\$900|420/month|420/mo' "$PANTHEON_ROOT/" "${RG_FLAGS[@]}" && FAILED=1 || true

# ─── Secret pattern scan (generic shapes for common credential formats) ─────
# OpenAI / Anthropic / OpenRouter style: sk-..., sk-ant-..., sk-or-...
rg -l 'sk-(ant-|or-|proj-)?[a-zA-Z0-9]{32,}' "$PANTHEON_ROOT/" "${RG_FLAGS[@]}" && FAILED=1 || true
# GitHub PATs: ghp_, gho_, ghu_, ghs_, ghr_, github_pat_
rg -l 'gh[pousr]_[A-Za-z0-9]{30,}|github_pat_[A-Za-z0-9_]{30,}' "$PANTHEON_ROOT/" "${RG_FLAGS[@]}" && FAILED=1 || true
# AWS access key IDs
rg -l 'AKIA[0-9A-Z]{16}' "$PANTHEON_ROOT/" "${RG_FLAGS[@]}" && FAILED=1 || true
# Slack tokens
rg -l 'xox[baprs]-[A-Za-z0-9-]{20,}' "$PANTHEON_ROOT/" "${RG_FLAGS[@]}" && FAILED=1 || true
# JWT (header.payload.signature, all base64url)
rg -l 'eyJ[A-Za-z0-9_-]{15,}\.eyJ[A-Za-z0-9_-]{15,}\.[A-Za-z0-9_-]{15,}' "$PANTHEON_ROOT/" "${RG_FLAGS[@]}" && FAILED=1 || true
# PEM-encoded private keys
rg -l "${RG_FLAGS[@]}" -e '-----BEGIN (RSA |EC |OPENSSH |DSA |ENCRYPTED |PGP )?PRIVATE KEY-----' "$PANTHEON_ROOT/" && FAILED=1 || true
# Connection strings with embedded credentials
rg -l '[a-z]+://[A-Za-z0-9_.-]+:[A-Za-z0-9_.@%-]+@' "$PANTHEON_ROOT/" "${RG_FLAGS[@]}" && FAILED=1 || true

# ─── Tracked-but-gitignored guard ───────────────────────────────────────────
# This catches the failure mode where a file was committed before its path
# was added to .gitignore — the .gitignore rule does NOT untrack existing
# files. Such files would still ship in the repo while ripgrep (respecting
# .gitignore) skips them, masking any leaks they contain.
if command -v git >/dev/null 2>&1 && [ -d "$PANTHEON_ROOT/.git" ]; then
  cd "$PANTHEON_ROOT"
  if git ls-files -z 2>/dev/null | xargs -0 -I {} git check-ignore "{}" 2>/dev/null | head -1 | grep -q .; then
    echo "scrub-check: tracked files exist in gitignored paths — these will ship despite .gitignore" >&2
    git ls-files -z | xargs -0 -I {} git check-ignore "{}" 2>/dev/null | head -10 >&2
    FAILED=1
  fi
fi

exit $FAILED
