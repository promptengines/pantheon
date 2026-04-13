#!/usr/bin/env python3
"""
Pantheon Dashboard — Model-policy reader.

Reads $PANTHEON_ROOT/model-policy.md and emits structured JSON for the
Model Policies tab:
  - path to the source file
  - H2 sections with raw markdown bodies (UI renders them as-is)
  - the raw file contents, for completeness

Historical note (2026-04-21): this used to read `model-policy.md` and parse a
`pantheon-default-stack` YAML block from it for the "Canonical Default
Stack" editor. `model-policy.md` has been retired — the dashboard itself is
now the continuous state view, so there's no separate state file to
parse. The eligible model roster (Tier 1 / Tier 2) lives in
`model-policy.md §11` and is rendered through the `sections` list below.

Usage: python3 policy.py
"""
from __future__ import annotations

import json
import os
import re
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
POLICY_MD = Path(os.environ.get("POLICY_MD", PANTHEON_ROOT / "model-policy.md"))


def split_sections(text: str):
    """Split on H2 (`## `) boundaries. Each section has a title + body."""
    sections = []
    current = None
    for line in text.splitlines():
        if line.startswith("## "):
            if current is not None:
                sections.append(current)
            current = {"title": line[3:].strip(), "body": []}
        elif current is not None:
            current["body"].append(line)
    if current is not None:
        sections.append(current)
    for s in sections:
        body = "\n".join(s["body"])
        body = re.sub(r"\n?---\n?\s*$", "", body)
        s["body"] = body.strip()
    return sections


def main():
    if not POLICY_MD.exists():
        json.dump({"ok": False, "error": f"model-policy.md not found at {POLICY_MD}"}, sys.stdout)
        return

    text = POLICY_MD.read_text()

    status = None
    sm = re.search(r"^\*\*Status\*\*:\s*(.+)$", text, re.MULTILINE)
    if sm:
        status = sm.group(1).strip()

    out = {
        "ok": True,
        "path": str(POLICY_MD),
        "status": status,
        # default_stack is preserved in the API shape but always None now
        # (was parsed from the retired model-policy.md; no equivalent in model-policy.md).
        "default_stack": None,
        "sections": split_sections(text),
        "raw": text,
    }
    json.dump(out, sys.stdout, indent=2)
    sys.stdout.write("\n")


if __name__ == "__main__":
    main()
