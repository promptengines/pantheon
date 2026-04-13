#!/usr/bin/env python3
"""
Pantheon Dashboard — per-Deity spend breakdown over a time window.

Emits:
  {
    "window": "24h",
    "window_seconds": 86400,
    "totals": { "billable": 1.06, "included": 0, "sessions": 42, "tokens": 120000 },
    "deities": [
      {
        "profile": "default", "display": "H_D", "emoji": "☉",
        "cost_billable": 0.34, "cost_included": 0.0,
        "sessions_billable": 3, "sessions_included": 12,
        "tokens_billable": 12000, "tokens_included": 80000,
        "breakdown": [
          {"model": "glm-5.1", "provider": "opencode-go", "billing": "included",
           "cost_usd": 0.0, "sessions": 12, "tokens": 80000},
          ...
        ]
      },
      ...
    ]
  }

Usage:
  python3 spend.py --window 24h
  python3 spend.py --window 7d
  python3 spend.py --window 30d

Data source: each Deity's `state.db` sessions table (same DB that `status.py`
reads). We classify each session as billable or included using the same rule
as status.py — `billing_mode` column is empty across the board, so the decision
is inferred from `billing_provider` + `:free` model suffix.
"""
from __future__ import annotations

import argparse
import json
import os
import sqlite3
import sys
import time
from pathlib import Path
from collections import defaultdict

HOME = Path.home()
HERMES_HOME = Path(os.environ.get("HERMES_HOME", HOME / ".hermes"))
PROFILES_DIR = HERMES_HOME / "profiles"

# Matches status.py META — single source of emojis/display names for the UI.
# We hardcode a small subset (display + emoji) here so spend.py doesn't have
# to import status.py (which has module-level state + a main()).
META = {
    "default":    {"display": "H_D",        "emoji": "☉"},
    "dzambhala":  {"display": "Dzambhala",  "emoji": "☸"},
    "thoth":      {"display": "Thoth",      "emoji": "𓁟"},
    "metis":      {"display": "Metis",      "emoji": "Δ"},
    "mahakala":   {"display": "Mahakala",   "emoji": "☷"},
    "prometheus": {"display": "Prometheus", "emoji": "♨"},
    "saraswati":  {"display": "Saraswati",  "emoji": "𑀭"},
    "hephaestus": {"display": "Hephaestus", "emoji": "⚒"},
    "tenjin":     {"display": "Tenjin",     "emoji": "✒"},
}

ORDER = ["default", "dzambhala", "thoth", "metis", "mahakala",
         "prometheus", "saraswati", "tenjin", "hephaestus"]

WINDOWS = {"24h": 86400, "7d": 604800, "30d": 2592000}


def is_included(model: str | None, provider: str | None) -> bool:
    """Mirror status.py classification. Subscription/OAuth sessions and
    OpenRouter ':free' models cost $0 marginally — count them as included,
    not billable, so the headline $ number stays honest."""
    if provider in ("opencode-go", "openai-codex"):
        return True
    if model and ":free" in model.lower():
        return True
    return False


def db_for_profile(profile: str) -> Path | None:
    if profile == "default":
        p = HERMES_HOME / "state.db"
    else:
        p = PROFILES_DIR / profile / "state.db"
    return p if p.exists() else None


def breakdown_for_profile(profile: str, cutoff: float) -> dict:
    """Read this Deity's state.db and roll up per (model, billing_provider)."""
    result = {
        "profile": profile,
        "display": META.get(profile, {}).get("display", profile),
        "emoji": META.get(profile, {}).get("emoji", "·"),
        "cost_billable": 0.0, "cost_included": 0.0,
        "sessions_billable": 0, "sessions_included": 0,
        "tokens_billable": 0, "tokens_included": 0,
        "breakdown": [],
        "has_db": False,
    }
    db_path = db_for_profile(profile)
    if db_path is None:
        return result
    result["has_db"] = True

    try:
        conn = sqlite3.connect(f"file:{db_path}?mode=ro", uri=True, timeout=2.0)
        cur = conn.cursor()
        cur.execute("""
            SELECT model, billing_provider,
                   input_tokens + output_tokens + cache_read_tokens +
                     cache_write_tokens + reasoning_tokens AS toks,
                   COALESCE(actual_cost_usd, estimated_cost_usd, 0) AS cost
              FROM sessions
             WHERE started_at >= ?
        """, (cutoff,))
        rows = cur.fetchall()
    except sqlite3.DatabaseError:
        return result
    finally:
        try:
            conn.close()
        except Exception:
            pass

    # Group by (model, provider). Each session either rolls into billable or
    # included — we surface both so the UI can tell "subscription $0" from
    # "no activity $0".
    buckets: dict[tuple, dict] = {}
    for model, prov, toks, cost in rows:
        key = (model or "?", prov or "?")
        included = is_included(model, prov)
        b = buckets.setdefault(key, {
            "model": key[0],
            "provider": key[1],
            "billing": "included" if included else "billable",
            "cost_usd": 0.0,
            "sessions": 0,
            "tokens": 0,
        })
        b["sessions"] += 1
        b["tokens"] += int(toks or 0)
        b["cost_usd"] += float(cost or 0)

        if included:
            result["sessions_included"] += 1
            result["tokens_included"] += int(toks or 0)
            result["cost_included"] += float(cost or 0)
        else:
            result["sessions_billable"] += 1
            result["tokens_billable"] += int(toks or 0)
            result["cost_billable"] += float(cost or 0)

    # Sort breakdown: billable first (descending cost), then included (descending tokens).
    bb = [b for b in buckets.values() if b["billing"] == "billable"]
    bi = [b for b in buckets.values() if b["billing"] == "included"]
    bb.sort(key=lambda b: b["cost_usd"], reverse=True)
    bi.sort(key=lambda b: b["tokens"], reverse=True)
    result["breakdown"] = bb + bi
    # Round for display.
    for b in result["breakdown"]:
        b["cost_usd"] = round(b["cost_usd"], 4)
    result["cost_billable"] = round(result["cost_billable"], 4)
    result["cost_included"] = round(result["cost_included"], 4)
    return result


def known_profiles() -> list[str]:
    profiles = []
    if (HERMES_HOME / "config.yaml").exists():
        profiles.append("default")
    if PROFILES_DIR.is_dir():
        for d in PROFILES_DIR.iterdir():
            if d.is_dir() and (d / "config.yaml").exists():
                profiles.append(d.name)
    # Keep META-only (established) Deities so the UI can show them with $0.
    for name in META:
        if name not in profiles:
            profiles.append(name)
    # Preferred order; unknown names fall to the end alphabetically.
    def rank(name: str) -> tuple:
        return (ORDER.index(name) if name in ORDER else 99, name)
    profiles.sort(key=rank)
    return profiles


def build(window: str) -> dict:
    if window not in WINDOWS:
        raise ValueError(f"window must be one of {list(WINDOWS)}")
    seconds = WINDOWS[window]
    cutoff = time.time() - seconds

    deities = [breakdown_for_profile(p, cutoff) for p in known_profiles()]
    totals = {
        "billable": round(sum(d["cost_billable"] for d in deities), 4),
        "included": round(sum(d["cost_included"] for d in deities), 4),
        "sessions": sum(d["sessions_billable"] + d["sessions_included"] for d in deities),
        "tokens":   sum(d["tokens_billable"] + d["tokens_included"] for d in deities),
    }
    # Sort Deities: billable cost desc, then sessions desc. Zero-activity
    # Deities drop to the bottom but stay visible.
    deities.sort(key=lambda d: (-d["cost_billable"],
                                -(d["sessions_billable"] + d["sessions_included"]),
                                d["display"].lower()))

    return {
        "window": window,
        "window_seconds": seconds,
        "cutoff_epoch": cutoff,
        "totals": totals,
        "deities": deities,
    }


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--window", default="24h", choices=list(WINDOWS))
    args = parser.parse_args()
    try:
        data = build(args.window)
    except ValueError as e:
        print(json.dumps({"ok": False, "error": str(e)}))
        return 1
    json.dump(data, sys.stdout, indent=2)
    sys.stdout.write("\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())
