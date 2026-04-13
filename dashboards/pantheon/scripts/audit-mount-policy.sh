#!/usr/bin/env bash
# audit-mount-policy.sh — Validate every profile's docker_volumes against
# the Pantheon mount policy (OVERSEER.md "Realm Write Permissions").
#
# Catches:
#   - missing `terminal.docker_volumes` in config.yaml
#   - empty `docker_volumes: []` (the "wipe" bug)
#   - mounts referencing non-existent host paths
#   - missing sibling-realm `:ro` overlays
#   - own-realm accidentally mounted `:ro` (would block writes)
#   - cwd pointing at a directory that won't exist inside the container
#
# Run before any gateway restart, and after any docker_volumes edit.
# Exit code: 0 = all clean, 1 = at least one profile has an issue.

set -eo pipefail

# Auto-detect the repo root (sentinel-based) unless overridden.
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
detect_pantheon_root() {
  if [ -n "${PANTHEON_ROOT:-}" ]; then echo "$PANTHEON_ROOT"; return; fi
  if [ -n "${HERMES_DESKTOP:-}" ]; then echo "$HERMES_DESKTOP"; return; fi
  local here="$SCRIPT_DIR" depth=0
  while [ "$depth" -lt 8 ]; do
    if [ -f "$here/monad.md" ] && [ -f "$here/Roster.md" ]; then echo "$here"; return; fi
    [ "$here" = "/" ] && break
    here="$(dirname "$here")"
    depth=$((depth+1))
  done
  # Last resort: parent of the dashboard directory.
  echo "$(cd "$SCRIPT_DIR/../.." && pwd)"
}
PANTHEON_ROOT="$(detect_pantheon_root)"
PROFILES_ROOT="${PROFILES_ROOT:-$HOME/.hermes/profiles}"
HD_CONFIG="${HD_CONFIG:-$HOME/.hermes/config.yaml}"

if ! command -v python3 >/dev/null 2>&1; then
  echo "FATAL: python3 not found." >&2
  exit 2
fi

PYBIN="python3"
if [ -x "$HOME/.hermes/hermes-agent/venv/bin/python3" ]; then
  PYBIN="$HOME/.hermes/hermes-agent/venv/bin/python3"
fi

# Build the list of realm directories — any immediate child of $PANTHEON_ROOT
# that contains a `<deity>.md` or SOUL.md is treated as a realm.
REALMS=()
while IFS= read -r d; do
  REALMS+=("$d")
done < <(
  for dir in "$PANTHEON_ROOT"/*/; do
    [ -d "$dir" ] || continue
    name="$(basename "$dir")"
    # Heuristic: realms have a SOUL.md or a single-word lowercase deity .md
    if [ -f "$dir/SOUL.md" ] || ls "$dir"/*.md 2>/dev/null | grep -qE '/[a-z][a-z_-]*\.md$'; then
      echo "$name"
    fi
  done | sort
)

# Map each profile to its OWN realm (per Roster.md).
# Update this function when adding a new Deity.
# (Using a function instead of associative array for bash 3.x / macOS compatibility.)
own_realm_for() {
  case "$1" in
    hd|default) echo "" ;;            # H_D writes /project, no own-realm overlay
    dzambhala)  echo "The Golden Pavilion of Dzambhala" ;;
    thoth)      echo "The Library of Thoth" ;;
    metis)      echo "The Inner Circle of Metis" ;;
    mahakala)   echo "The Vajra Fortress of Mahakala" ;;
    prometheus) echo "The Spark of Prometheus" ;;
    saraswati)  echo "The Lotus Hall of Saraswati" ;;
    hephaestus) echo "The Forge of Hephaestus" ;;
    muse)       echo "The Mirror of the Muse" ;;
    tenjin)     echo "The Office of Tenjin" ;;
    *)          echo "__UNKNOWN__" ;;
  esac
}

EXIT=0
audit_one() {
  local label="$1"
  local config_path="$2"
  local own_realm="$3"

  if [ ! -f "$config_path" ]; then
    echo "  $label: SKIP (no config.yaml at $config_path)"
    return
  fi

  local results
  results=$("$PYBIN" - "$config_path" "$own_realm" "$PANTHEON_ROOT" "${REALMS[@]}" <<'PY'
import sys, yaml, os, json
path = sys.argv[1]
own = sys.argv[2]
hermes_root = sys.argv[3]
realms = sys.argv[4:]

errors = []
warnings = []

try:
    with open(path) as f:
        cfg = yaml.safe_load(f) or {}
except Exception as e:
    print(f"FAIL: cannot parse YAML: {e}")
    sys.exit(1)

t = cfg.get('terminal', {})
volumes = t.get('docker_volumes')

if volumes is None:
    errors.append("terminal.docker_volumes is MISSING — relying on .env is unreliable")
elif volumes == []:
    errors.append("terminal.docker_volumes is EMPTY LIST [] — wipes all mounts")
else:
    # Validate each mount: host path exists, parse host:container[:opts]
    seen_realms_ro = set()
    own_mounted_ro = False
    has_project_root = False
    for m in volumes:
        parts = m.split(':')
        host = parts[0]
        if not os.path.exists(host):
            errors.append(f"host path missing: {host}")
        # Detect /project root mount (host = PANTHEON_ROOT, target = /project)
        if len(parts) >= 2 and host == hermes_root and parts[1] == '/project':
            has_project_root = True
        # Detect sibling-realm :ro overlays
        for r in realms:
            target = f"/project/{r}"
            if len(parts) >= 2 and parts[1] == target:
                if len(parts) >= 3 and 'ro' in parts[2]:
                    seen_realms_ro.add(r)
                    if own and r == own:
                        own_mounted_ro = True
    if not has_project_root:
        errors.append(f"missing root mount: {hermes_root}:/project")
    if own and own_mounted_ro:
        errors.append(f"own realm {own!r} is mounted :ro — should be writable via /project")
    # Missing sibling realms (skip own; H_D has empty own and gets no realm overlays)
    if own:
        missing = [r for r in realms if r != own and r not in seen_realms_ro]
        if missing:
            errors.append(f"missing :ro overlays for: {', '.join(missing)}")

# Check cwd resolves to a real dir inside /project
cwd = t.get('cwd', '')
if cwd and cwd != '/project' and cwd.startswith('/project/'):
    realm_name = cwd[len('/project/'):]
    host_path = os.path.join(hermes_root, realm_name)
    if not os.path.isdir(host_path):
        errors.append(f"cwd {cwd!r} → host {host_path!r} does not exist")

if errors:
    for e in errors:
        print(f"ERROR: {e}")
    sys.exit(1)
else:
    n = len(volumes) if volumes else 0
    print(f"OK ({n} mounts)")
PY
  ) || EXIT=1
  echo "  $label: $results"
}

echo "=== Pantheon mount policy audit ==="
echo "Pantheon root: $PANTHEON_ROOT"
echo "Realms found: ${#REALMS[@]}"
echo ""

audit_one "H_D                " "$HD_CONFIG" ""
for d in "$PROFILES_ROOT"/*; do
  [ -d "$d" ] || continue
  name=$(basename "$d")
  own=$(own_realm_for "$name")
  if [ "$own" = "__UNKNOWN__" ]; then
    echo "  $name: WARN — not in own_realm_for(); update the script when adding a deity"
    EXIT=1
    continue
  fi
  audit_one "$(printf '%-19s' "$name")" "$d/config.yaml" "$own"
done

echo ""
if [ "$EXIT" -eq 0 ]; then
  echo "✓ All profiles pass mount policy."
else
  echo "✗ At least one profile has an issue. Fix before restarting any gateway."
fi
exit "$EXIT"
