#!/usr/bin/env python3
"""
Pantheon Dashboard — canonical heartbeat registry reader.

Reads `$PANTHEON_ROOT/portal/registry/heartbeats.yaml` (the source of truth
maintained by H_D) and emits it grouped by profile for the dashboard UI.
Returns gracefully if the file is missing — heartbeat registry is optional.
This is orthogonal to `status.py`'s per-Deity `cron/` directory scan: that
one shows which jobs the gateway is actually wired to run; this one shows
which jobs the Pantheon SAYS each Deity should run. The UI surfaces both
so drift is visible.

Usage:
  python3 heartbeats.py
"""
from __future__ import annotations

import json
import os
import sys
from pathlib import Path

HOME = Path.home()


def _detect_pantheon_root() -> Path:
    if "PANTHEON_ROOT" in os.environ:
        return Path(os.environ["PANTHEON_ROOT"]).resolve()
    if "HERMES_DESKTOP" in os.environ:
        return Path(os.environ["HERMES_DESKTOP"]).resolve()
    here = Path(__file__).resolve().parent
    for _ in range(8):
        if (here / "monad.md").exists() and (here / "Roster.md").exists():
            return here
        if here.parent == here:
            break
        here = here.parent
    # Last resort: parent of the dashboard directory.
    return Path(__file__).resolve().parent.parent


PANTHEON_ROOT = _detect_pantheon_root()
REGISTRY = Path(os.environ.get(
    "HEARTBEATS_REGISTRY",
    PANTHEON_ROOT / "portal" / "registry" / "heartbeats.yaml",
))

# Registry uses human-friendly owner names; dashboard keys Deities by Hermes
# profile id. Map each owner → profile so the UI can attach heartbeats to
# the right card. Unknown owners fall through untranslated (and just appear
# under their raw owner label).
OWNER_TO_PROFILE = {
    "hermetic-demiurge": "default",
    "dzambhala":         "dzambhala",
    "thoth":             "thoth",
    "metis":             "metis",
    "mahakala":          "mahakala",
    "prometheus":        "prometheus",
    "saraswati":         "saraswati",
    "tenjin":            "tenjin",
    "hephaestus":        "hephaestus",
    "muse":              "muse",
}


def _load_yaml():
    """Prefer stdlib-free PyYAML if available; otherwise borrow Hermes's venv."""
    try:
        import yaml as _yaml
        return _yaml
    except ImportError:
        pass
    # Fall back to the hermes venv which we know has PyYAML installed.
    for candidate in (
        HOME / ".hermes" / "hermes-agent" / "venv" / "lib",
    ):
        if not candidate.exists():
            continue
        for py_dir in candidate.iterdir():
            site = py_dir / "site-packages"
            if site.exists():
                sys.path.insert(0, str(site))
                try:
                    import yaml as _yaml
                    return _yaml
                except ImportError:
                    continue
    raise ImportError("PyYAML unavailable (tried stdlib + hermes venv)")


def build() -> dict:
    if not REGISTRY.exists():
        # Registry is optional in OSS deployments — return empty payload, not an error.
        return {
            "ok": True,
            "path": str(REGISTRY),
            "exists": False,
            "total": 0,
            "by_profile": {},
        }
    try:
        yaml = _load_yaml()
        doc = yaml.safe_load(REGISTRY.read_text()) or {}
    except Exception as e:
        return {"ok": False, "error": f"parse failed: {e}", "path": str(REGISTRY)}

    entries = doc.get("heartbeats", []) or []
    by_profile: dict[str, list[dict]] = {}
    for h in entries:
        if not isinstance(h, dict):
            continue
        owner = (h.get("owner") or "").strip()
        profile = OWNER_TO_PROFILE.get(owner, owner)
        # Keep the registry row intact; the UI/status merger reads fields directly.
        by_profile.setdefault(profile, []).append(h)

    # Sort each Deity's heartbeats by schedule for stable display.
    for profile, rows in by_profile.items():
        rows.sort(key=lambda r: (r.get("schedule") or "", r.get("id") or ""))

    return {
        "ok": True,
        "path": str(REGISTRY),
        "mtime": REGISTRY.stat().st_mtime,
        "total": len(entries),
        "by_profile": by_profile,
    }


if __name__ == "__main__":
    json.dump(build(), sys.stdout, indent=2, default=str)
    sys.stdout.write("\n")
