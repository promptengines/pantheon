#!/bin/bash
# Pantheon Dashboard — Switch a single Deity's model/provider/base_url.
#
# Usage: switch-model.sh <profile> <model> <provider> <base_url> [slot]
#   profile   "default" for H_D, else profile name under ~/.hermes/profiles/
#   model     model ID (e.g. moonshotai/kimi-k2.5)
#   provider  provider ID (e.g. openrouter, opencode-go, nous)
#   base_url  provider base URL (e.g. https://openrouter.ai/api/v1)
#   slot      optional: chat | compression | delegation | all  (default: all)
#
# Updates (when slot=all):
#   model.{default, provider, base_url}
#   compression.{summary_model, summary_provider, summary_base_url}
#   delegation.{model, provider, base_url}
#
# When slot is one of chat/compression/delegation, only that slot's three
# fields are touched — the other two stay as-is.
#
# Safety:
#   1. Uses ruamel.yaml for round-trip YAML (preserves comments + style).
#   2. Writes to a temp file, re-parses it, only then atomically replaces config.yaml.
#   3. On any failure (parse error, exception, mismatch), restores the .bak.<ts>
#      backup and exits non-zero with diagnostic JSON.
#
# Historical note (2026-04-21 incident): the previous regex-based patcher had a
# `\s*` that swallowed newlines, which on empty-value fields (`base_url: \n`)
# produced a broken layout where the new value landed on the next unindented
# line. Back-to-back invocations compounded the damage. ruamel.yaml eliminates
# that class entirely by parsing the structure, not the text.
#
# Output (JSON): {"ok": true/false, "profile": ..., "model": ..., "provider": ...,
#                 "base_url": ..., "backup": ..., "fields_changed": N, "error": ...}

set -uo pipefail

if [ "$#" -lt 4 ] || [ "$#" -gt 5 ]; then
  printf '{"ok":false,"error":"usage: switch-model.sh <profile> <model> <provider> <base_url> [slot]"}\n'
  exit 2
fi

PROFILE="$1"
MODEL="$2"
PROVIDER="$3"
BASE_URL="$4"
SLOT="${5:-all}"

case "$SLOT" in
  chat|compression|delegation|all) ;;
  *)
    printf '{"ok":false,"error":"slot must be one of: chat, compression, delegation, all (got %s)"}\n' "$SLOT"
    exit 2
    ;;
esac

HERMES_HOME="${HERMES_HOME:-$HOME/.hermes}"
HERMES_PY="${HERMES_PY:-$HERMES_HOME/hermes-agent/venv/bin/python3}"

if [ ! -x "$HERMES_PY" ]; then
  printf '{"ok":false,"error":"hermes venv python3 not found at %s"}\n' "$HERMES_PY"
  exit 1
fi

if [ "$PROFILE" = "default" ]; then
  CFG="$HERMES_HOME/config.yaml"
else
  CFG="$HERMES_HOME/profiles/$PROFILE/config.yaml"
fi

if [ ! -f "$CFG" ]; then
  printf '{"ok":false,"profile":"%s","error":"config not found: %s"}\n' "$PROFILE" "$CFG"
  exit 1
fi

export P_PROFILE="$PROFILE" P_MODEL="$MODEL" P_PROVIDER="$PROVIDER" P_BASE_URL="$BASE_URL" P_SLOT="$SLOT" CFG="$CFG"

"$HERMES_PY" - <<'PYEOF'
import json, os, shutil, sys, time
from pathlib import Path

try:
    from ruamel.yaml import YAML
except ImportError as e:
    print(json.dumps({"ok": False, "error": f"ruamel.yaml unavailable in hermes venv: {e}. Install with: {sys.executable} -m pip install ruamel.yaml"}))
    sys.exit(1)

cfg_path   = Path(os.environ["CFG"])
profile    = os.environ["P_PROFILE"]
new_model  = os.environ["P_MODEL"]
new_prov   = os.environ["P_PROVIDER"]
new_url    = os.environ["P_BASE_URL"]
slot       = os.environ.get("P_SLOT", "all")

# 1. Backup (never mutate the original without a recovery path).
backup = cfg_path.with_suffix(cfg_path.suffix + f".bak.{int(time.time())}")
shutil.copy2(cfg_path, backup)

# 2. Parse existing YAML with round-trip loader (preserves comments + style).
yaml = YAML()
yaml.preserve_quotes = True
yaml.indent(mapping=2, sequence=4, offset=2)
try:
    with cfg_path.open() as f:
        doc = yaml.load(f)
except Exception as e:
    print(json.dumps({"ok": False, "profile": profile, "error": f"parse failed (pre-edit): {e}", "backup": str(backup)}))
    sys.exit(1)

# 3. Apply the edits. Track field-level changes so the API response
#    can tell whether anything actually moved.
changes = 0

def set_if_present(section: str, key: str, value) -> bool:
    """Set doc[section][key] = value. The parent section must already exist
    as a mapping (we don't create new top-level sections), but within that
    section we'll INSERT the key if it's missing — that's what makes per-slot
    switching of a previously-inherited slot work (e.g. compression.summary_*
    is absent on a Deity that's been inheriting chat, and picking a model for
    Compression should set an explicit override, not silently no-op).
    Returns True if changed."""
    global changes
    if doc is None: return False
    sec = doc.get(section)
    if not isinstance(sec, dict):
        return False
    if sec.get(key) != value:
        sec[key] = value
        changes += 1
        return True
    return False

# Apply the edit to whichever slot(s) were requested. Per-slot switching
# lets the Deity cards treat chat/compression/delegation as independent
# knobs — match the real config.yaml layout rather than forcing uniformity.
if slot in ("chat", "all"):
    set_if_present("model", "default",  new_model)
    set_if_present("model", "provider", new_prov)
    set_if_present("model", "base_url", new_url)

if slot in ("compression", "all"):
    set_if_present("compression", "summary_model",    new_model)
    set_if_present("compression", "summary_provider", new_prov)
    set_if_present("compression", "summary_base_url", new_url)

if slot in ("delegation", "all"):
    set_if_present("delegation", "model",    new_model)
    set_if_present("delegation", "provider", new_prov)
    set_if_present("delegation", "base_url", new_url)

# 4. Write atomically: dump to a sibling temp file, re-parse it to confirm
#    it's valid YAML, then replace. If anything fails, the original is intact
#    and the backup is also intact.
tmp = cfg_path.with_suffix(cfg_path.suffix + ".tmp")
try:
    with tmp.open("w") as f:
        yaml.dump(doc, f)
    with tmp.open() as f:
        verify = yaml.load(f)
    if not isinstance(verify, dict):
        raise ValueError("verification parse did not produce a mapping")
    # Verify the slot we actually wrote — not always `model.default`.
    slot_checks = {
        "chat":        ("model",       ("default", "provider", "base_url")),
        "compression": ("compression", ("summary_model", "summary_provider", "summary_base_url")),
        "delegation":  ("delegation",  ("model", "provider", "base_url")),
    }
    targets = ["chat", "compression", "delegation"] if slot == "all" else [slot]
    for t in targets:
        sec_name, (mk, pk, uk) = slot_checks[t]
        sec = verify.get(sec_name) or {}
        if sec.get(mk) != new_model or sec.get(pk) != new_prov or sec.get(uk) != new_url:
            raise ValueError(
                f"post-write verification mismatch for slot '{t}': "
                f"{sec_name}.{mk}={sec.get(mk)!r} (expected {new_model!r})"
            )
    tmp.replace(cfg_path)  # atomic on POSIX same-filesystem
except Exception as e:
    try: tmp.unlink()
    except Exception: pass
    print(json.dumps({
        "ok": False, "profile": profile,
        "error": f"write/verify failed — original untouched: {e}",
        "backup": str(backup),
    }))
    sys.exit(1)

# 5. Final cross-check: re-open the written config and confirm it parses
#    cleanly from disk. Belt-and-suspenders against any filesystem weirdness.
try:
    with cfg_path.open() as f:
        final = yaml.load(f)
    # Re-use the same slot-aware check as above.
    slot_checks = {
        "chat":        ("model",       "default"),
        "compression": ("compression", "summary_model"),
        "delegation":  ("delegation",  "model"),
    }
    for t in (["chat", "compression", "delegation"] if slot == "all" else [slot]):
        sec_name, key = slot_checks[t]
        sec = (final or {}).get(sec_name) or {}
        if sec.get(key) != new_model:
            raise ValueError(f"final read mismatch on {sec_name}.{key}: {sec.get(key)!r}")
except Exception as e:
    shutil.copy2(backup, cfg_path)
    print(json.dumps({
        "ok": False, "profile": profile,
        "error": f"final read-back failed; restored from backup: {e}",
        "backup": str(backup),
    }))
    sys.exit(1)

print(json.dumps({
    "ok": True,
    "profile": profile,
    "config":  str(cfg_path),
    "backup":  str(backup),
    "fields_changed": changes,
    "slot":     slot,
    "model":    new_model,
    "provider": new_prov,
    "base_url": new_url,
}))
PYEOF
