#!/usr/bin/env python3
"""
Pantheon Dashboard — daily Actual/Implied series for sparkline rendering.

Returns one entry per day for the last `days` days (default 30), bucketed
locally by `started_at`. Two rollups in one payload so the dashboard makes
one call instead of N:

  {
    "days": ["2026-03-27", ..., "2026-04-25"],
    "deities":   { "default":   {"actual": [...30...], "implied": [...30...]}, ... },
    "providers": { "nous":      {"actual": [...30...], "implied": [...30...]}, ... }
  }

Same is_included rule as status.py / spend.py / spend_by_provider.py:
  - flat-seat (opencode-go, openai-codex) → implied
  - any :free model on any provider       → implied
  - everything else metered               → actual

Usage:
  python3 spend_timeseries.py --days 30
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import os
import sqlite3
import sys
import time
from pathlib import Path

HOME = Path.home()
HERMES_HOME = Path(os.environ.get("HERMES_HOME", HOME / ".hermes"))
PROFILES_DIR = HERMES_HOME / "profiles"

DEITY_ORDER = ["default", "dzambhala", "thoth", "metis", "mahakala",
               "prometheus", "saraswati", "tenjin", "hephaestus"]


def is_included(model: str | None, provider: str | None) -> bool:
    if provider in ("opencode-go", "openai-codex"):
        return True
    if model and ":free" in model.lower():
        return True
    return False


def db_for_profile(profile: str) -> Path | None:
    p = (HERMES_HOME / "state.db") if profile == "default" else (PROFILES_DIR / profile / "state.db")
    return p if p.exists() else None


def known_profiles() -> list[str]:
    out = []
    if (HERMES_HOME / "config.yaml").exists():
        out.append("default")
    if PROFILES_DIR.is_dir():
        for d in sorted(PROFILES_DIR.iterdir()):
            if d.is_dir() and (d / "config.yaml").exists() and d.name not in out:
                out.append(d.name)
    out.sort(key=lambda n: (DEITY_ORDER.index(n) if n in DEITY_ORDER else 99, n))
    return out


def build(days: int) -> dict:
    now = time.time()
    cutoff = now - days * 86400
    today = dt.date.today()
    day_keys = [(today - dt.timedelta(days=days - 1 - i)).isoformat() for i in range(days)]
    day_index = {k: i for i, k in enumerate(day_keys)}

    deities: dict[str, dict] = {}
    providers: dict[str, dict] = {}

    for prof in known_profiles():
        db = db_for_profile(prof)
        if db is None:
            continue
        actual = [0.0] * days
        implied = [0.0] * days
        try:
            conn = sqlite3.connect(f"file:{db}?mode=ro", uri=True, timeout=2.0)
            cur = conn.cursor()
            cur.execute("""
                SELECT model, billing_provider, started_at,
                       COALESCE(actual_cost_usd, estimated_cost_usd, 0)
                  FROM sessions WHERE started_at >= ?
            """, (cutoff,))
            rows = cur.fetchall()
        except sqlite3.DatabaseError:
            rows = []
        finally:
            try: conn.close()
            except Exception: pass

        for model, prov, started, cost in rows:
            try:
                d_iso = dt.date.fromtimestamp(float(started)).isoformat()
            except (TypeError, ValueError):
                continue
            i = day_index.get(d_iso)
            if i is None:
                continue
            c = float(cost or 0)
            inc = is_included(model, prov)
            if inc:
                implied[i] += c
            else:
                actual[i] += c
            pkey = prov or "?"
            pdata = providers.setdefault(pkey, {"actual": [0.0] * days, "implied": [0.0] * days})
            if inc:
                pdata["implied"][i] += c
            else:
                pdata["actual"][i] += c

        deities[prof] = {
            "actual":  [round(x, 4) for x in actual],
            "implied": [round(x, 4) for x in implied],
        }

    for pdata in providers.values():
        pdata["actual"]  = [round(x, 4) for x in pdata["actual"]]
        pdata["implied"] = [round(x, 4) for x in pdata["implied"]]

    return {"days": day_keys, "deities": deities, "providers": providers}


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--days", type=int, default=30)
    args = parser.parse_args()
    if args.days < 1 or args.days > 365:
        print(json.dumps({"ok": False, "error": "days out of range"}))
        return 1
    json.dump(build(args.days), sys.stdout, indent=2, default=str)
    sys.stdout.write("\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())
