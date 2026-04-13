#!/usr/bin/env python3
"""
Pantheon Dashboard — Important docs catalog.

Returns a curated list of top-level Pantheon docs (foundations, governance,
roster, operations) with metadata. The dashboard's Docs tab renders these
as cards; the actual content is fetched via /api/deity-md which already
reads any .md under $PANTHEON_ROOT.

Usage: python3 docs.py
"""
from __future__ import annotations

import json
import os
import sys
import time
from pathlib import Path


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

# Curated catalog. Ordering matters — this is what the UI shows top to bottom.
CATALOG = [
    # ─── Foundations ───────────────────────────────────────────────────
    {"category": "Foundations", "file": "monad.md",
     "title": "monad.md",
     "blurb": "The supreme ground truth. One sentence. Supersedes everything."},
    {"category": "Foundations", "file": "pantheon.md",
     "title": "pantheon.md",
     "blurb": "What Pantheon IS — concept, document hierarchy, memory systems."},

    # ─── Governance ────────────────────────────────────────────────────
    {"category": "Governance", "file": "OVERSEER.md",
     "title": "OVERSEER.md — Controller context",
     "blurb": "Host-side operating rules: profile layout, Telegram/Docker, realm volumes, git auth."},
    {"category": "Governance", "file": "AGENTS.md",
     "title": "AGENTS.md — Deity rules",
     "blurb": "Operating rules every Deity follows inside Docker — principles, realm access, comms."},
    {"category": "Governance", "file": "model-policy.md",
     "title": "model-policy.md — Model policy + eligible roster",
     "blurb": "Two-tier rule, cohort semantics, fallback, verification, and the Tier-1/Tier-2 eligible-model roster (§11). Per-Deity state is live on this dashboard, not in a markdown file."},

    # ─── Roster & Realms ───────────────────────────────────────────────
    {"category": "Roster & Realms", "file": "Roster.md",
     "title": "Roster.md",
     "blurb": "Full Pantheon — archetype, role, profile, realm, budget, scope, status."},
    {"category": "Roster & Realms", "file": "Realms.md",
     "title": "Realms.md",
     "blurb": "Realm → Deity mapping + naming convention."},

    # ─── Operations ────────────────────────────────────────────────────
    {"category": "Operations", "file": "deity-setup.md",
     "title": "deity-setup.md",
     "blurb": "How to create and register a new Deity."},
    {"category": "Operations", "file": "hermes-how-to.md",
     "title": "hermes-how-to.md",
     "blurb": "Operational guide and gotchas."},
    {"category": "Operations", "file": "hermes-model-resolution.md",
     "title": "hermes-model-resolution.md",
     "blurb": "How Hermes resolves provider / model / API-key at startup."},
    {"category": "Operations", "file": "honcho-setup.md",
     "title": "honcho-setup.md",
     "blurb": "Cross-session user modeling — setup and config."},
    {"category": "Operations", "file": "qmd-setup.md",
     "title": "qmd-setup.md",
     "blurb": "QMD hybrid search — collections, MCP, reindexing."},
    {"category": "Operations", "file": "SETUP.md",
     "title": "SETUP.md",
     "blurb": "Deep reference for installation, configuration, and recovery."},
    {"category": "Operations", "file": "CONTRIBUTING.md",
     "title": "CONTRIBUTING.md",
     "blurb": "How to contribute — branch flow, scrub guard, deity additions."},
]


def main() -> int:
    out = []
    for d in CATALOG:
        p = PANTHEON_ROOT / d["file"]
        if p.exists():
            st = p.stat()
            out.append({
                **d,
                "path": str(p),
                "exists": True,
                "size_bytes": st.st_size,
                "mtime": time.strftime("%Y-%m-%d %H:%M", time.localtime(st.st_mtime)),
            })
        else:
            out.append({**d, "path": str(p), "exists": False,
                        "size_bytes": 0, "mtime": None})

    # Group by category preserving order
    grouped = []
    seen: dict[str, int] = {}
    for item in out:
        cat = item["category"]
        if cat not in seen:
            seen[cat] = len(grouped)
            grouped.append({"category": cat, "docs": []})
        grouped[seen[cat]]["docs"].append(item)

    json.dump({"categories": grouped, "root": str(PANTHEON_ROOT)}, sys.stdout, indent=2)
    sys.stdout.write("\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())
