#!/usr/bin/env python3
"""
Pantheon Dashboard — provider-pivoted spend with subscription-cost allocation.

For each provider, return:
  - implied_total_window  → sum of state.db's per-token retail estimates ("what
                            this would have cost if we paid per-token")
  - actual_total_window   → what the user is actually out of pocket. For API
                            providers, equals implied. For subscription/OAuth
                            providers, equals the pro-rated flat seat cost
                            for the window (not the metered retail).
  - per-Deity rollup with implied_usd, actual_usd, sessions, tokens

Allocation strategy for the subscription seat across Deities:
  1. If sum(implied) > 0 → pro-rata by implied retail spend
  2. Else if sum(tokens) > 0 → pro-rata by tokens (covers providers like
     openai-codex that don't populate cost_usd at all)
  3. Else equal split

The flat seat costs are hardcoded — these are the Pantheon's actual line
items, not metered. If the Principal upgrades a tier, update FLAT_COSTS_USD_30D.

Usage:
  python3 spend_by_provider.py --window 24h
"""
from __future__ import annotations

import argparse
import json
import os
import sqlite3
import sys
import time
from collections import defaultdict
from pathlib import Path

HOME = Path.home()
HERMES_HOME = Path(os.environ.get("HERMES_HOME", HOME / ".hermes"))
PROFILES_DIR = HERMES_HOME / "profiles"

# Flat monthly seat costs that the Principal actually pays. The window-prorate
# math treats 1 month = 30 days; 24h = 1/30 of monthly, 7d = 7/30, 30d = full.
FLAT_COSTS_USD_30D = {
    "opencode-go":  10.0,
    "openai-codex": 20.0,
}

# Mirrors providers.py — defines what a provider "is" so the UI can paint.
# Nous Portal is metered like any other API (paid Kimi, etc.); the dashboard
# treats free-model sessions as "Implied" via the :free heuristic.
PROVIDER_META = {
    "openrouter":   {"label": "OpenRouter",   "kind": "api",          "dashboard_url": "https://openrouter.ai/credits"},
    "opencode-go":  {"label": "OpenCode Go",  "kind": "subscription", "dashboard_url": "https://opencode.ai/"},
    "nous":         {"label": "Nous Portal",  "kind": "api",          "dashboard_url": "https://portal.nousresearch.com/"},
    "openai-codex": {"label": "OpenAI Codex", "kind": "oauth",        "dashboard_url": "https://chatgpt.com/"},
    "fireworks":    {"label": "Fireworks AI", "kind": "api",          "dashboard_url": "https://fireworks.ai/account/billing"},
    "anthropic":    {"label": "Anthropic",    "kind": "api",          "dashboard_url": "https://console.anthropic.com/settings/usage"},
    "openai":       {"label": "OpenAI",       "kind": "api",          "dashboard_url": "https://platform.openai.com/usage"},
}

DISPLAY_META = {
    "default":    {"display": "H_D",        "emoji": "☉"},
    "dzambhala":  {"display": "Dzambhala",  "emoji": "☸"},
    "thoth":      {"display": "Thoth",      "emoji": "𓁟"},
    "metis":      {"display": "Metis",      "emoji": "Δ"},
    "mahakala":   {"display": "Mahakala",   "emoji": "☷"},
    "prometheus": {"display": "Prometheus", "emoji": "♨"},
    "saraswati":  {"display": "Saraswati",  "emoji": "𑀭"},
    "tenjin":     {"display": "Tenjin",     "emoji": "✒"},
    "hephaestus": {"display": "Hephaestus", "emoji": "⚒"},
}

ORDER = list(DISPLAY_META.keys())
WINDOWS = {"24h": 86400, "7d": 604800, "30d": 2592000}


def db_for_profile(profile: str) -> Path | None:
    p = (HERMES_HOME / "state.db") if profile == "default" else (PROFILES_DIR / profile / "state.db")
    return p if p.exists() else None


def known_profiles() -> list[str]:
    out = []
    if (HERMES_HOME / "config.yaml").exists():
        out.append("default")
    if PROFILES_DIR.is_dir():
        for d in sorted(PROFILES_DIR.iterdir()):
            if d.is_dir() and (d / "config.yaml").exists():
                out.append(d.name)
    for name in DISPLAY_META:
        if name not in out:
            out.append(name)
    out.sort(key=lambda n: (ORDER.index(n) if n in ORDER else 99, n))
    return out


def collect_sessions(profile: str, cutoff: float) -> list[dict]:
    db = db_for_profile(profile)
    if db is None:
        return []
    try:
        conn = sqlite3.connect(f"file:{db}?mode=ro", uri=True, timeout=2.0)
        cur = conn.cursor()
        cur.execute("""
            SELECT model, billing_provider,
                   input_tokens + output_tokens + cache_read_tokens +
                     cache_write_tokens + reasoning_tokens AS toks,
                   COALESCE(actual_cost_usd, estimated_cost_usd, 0) AS cost
              FROM sessions WHERE started_at >= ?
        """, (cutoff,))
        rows = []
        for model, prov, toks, cost in cur.fetchall():
            if not prov:
                continue   # can't attribute to a provider
            rows.append({
                "profile": profile,
                "model": model or "?",
                "provider": prov,
                "tokens": int(toks or 0),
                "cost_usd": float(cost or 0),
            })
        return rows
    except sqlite3.DatabaseError:
        return []
    finally:
        try:
            conn.close()
        except Exception:
            pass


def build(window: str) -> dict:
    if window not in WINDOWS:
        raise ValueError(f"window must be one of {list(WINDOWS)}")
    seconds = WINDOWS[window]
    cutoff = time.time() - seconds
    window_fraction_30d = seconds / (30 * 86400)

    # Collect every session row across every Deity.
    all_rows: list[dict] = []
    for prof in known_profiles():
        all_rows.extend(collect_sessions(prof, cutoff))

    # Per-session classification — same rule as status.py.
    def is_included(model: str | None, provider: str | None) -> bool:
        if provider in ("opencode-go", "openai-codex"):
            return True
        if model and ":free" in model.lower():
            return True
        return False

    # Group: provider → profile → totals. Each session is classified as
    # "implied" (flat-seat or :free model — no $ paid per call) or "actual"
    # (metered API charge — out of pocket).
    def _new_pf():
        return {"sessions": 0, "tokens": 0,
                "implied_usd": 0.0, "actual_usd": 0.0,
                "models": defaultdict(lambda: {"sessions": 0, "tokens": 0,
                                                "implied_usd": 0.0, "actual_usd": 0.0})}
    by_prov: dict[str, dict] = {}
    for r in all_rows:
        prov = r["provider"]
        bucket = by_prov.setdefault(prov, {
            "profiles": defaultdict(_new_pf),
            "implied_total": 0.0,
            "actual_total":  0.0,
            "tokens_total": 0,
            "sessions_total": 0,
        })
        included = is_included(r["model"], prov)
        col = "implied_usd" if included else "actual_usd"
        p = bucket["profiles"][r["profile"]]
        p["sessions"] += 1
        p["tokens"]   += r["tokens"]
        p[col] += r["cost_usd"]
        m = p["models"][r["model"]]
        m["sessions"] += 1
        m["tokens"]   += r["tokens"]
        m[col] += r["cost_usd"]
        if included:
            bucket["implied_total"] += r["cost_usd"]
        else:
            bucket["actual_total"]  += r["cost_usd"]
        bucket["tokens_total"]  += r["tokens"]
        bucket["sessions_total"] += 1

    # Build per-provider output.
    providers_out = []
    grand_implied = 0.0
    grand_actual = 0.0
    for pid, meta in PROVIDER_META.items():
        bucket = by_prov.get(pid, {
            "profiles": {},
            "implied_total": 0.0,
            "actual_total": 0.0,
            "tokens_total": 0,
            "sessions_total": 0,
        })
        # Flat-seat fee — only opencode-go and openai-codex have one. Surfaces
        # as its own tile; not rolled into Actual or Implied.
        flat_30d = FLAT_COSTS_USD_30D.get(pid, 0.0)
        window_seat_cost = round(flat_30d * window_fraction_30d, 4) if flat_30d else 0.0

        implied_total = round(bucket["implied_total"], 4)
        actual_total  = round(bucket["actual_total"], 4)
        is_metered    = (meta["kind"] == "api")

        # Per-Deity rows: both columns can be populated when a Deity uses
        # both paid and free models on the same provider (e.g. OpenRouter).
        deity_rows = []
        if bucket["profiles"]:
            for prof, p in bucket["profiles"].items():
                models_sorted = sorted(
                    [{"model": m, **v} for m, v in p["models"].items()],
                    key=lambda x: (-(x["implied_usd"] + x["actual_usd"]),
                                    -x["tokens"], x["model"]),
                )
                for m in models_sorted:
                    m["implied_usd"] = round(m["implied_usd"], 4)
                    m["actual_usd"]  = round(m["actual_usd"], 4)
                deity_rows.append({
                    "profile": prof,
                    "display": DISPLAY_META.get(prof, {}).get("display", prof),
                    "emoji":   DISPLAY_META.get(prof, {}).get("emoji", "·"),
                    "sessions": p["sessions"],
                    "tokens": p["tokens"],
                    "implied_usd": round(p["implied_usd"], 4),
                    "actual_usd":  round(p["actual_usd"], 4),
                    "models": models_sorted,
                })
            deity_rows.sort(key=lambda d: (-(d["actual_usd"] + d["implied_usd"]),
                                            -d["tokens"], d["display"]))

        grand_implied += implied_total
        grand_actual  += actual_total

        providers_out.append({
            "id": pid,
            "label": meta["label"],
            "kind": meta["kind"],
            "dashboard_url": meta["dashboard_url"],
            "flat_cost_30d_usd": flat_30d,
            "seat_fee_window_usd": window_seat_cost,
            "is_metered": is_metered,
            "implied_total_usd": implied_total,
            "actual_total_usd":  actual_total,
            "sessions_total": bucket["sessions_total"],
            "tokens_total":   bucket["tokens_total"],
            "deities": deity_rows,
        })

    # Sort providers: actual cost desc, then implied, then label.
    providers_out.sort(key=lambda p: (-(p["actual_total_usd"] + p["implied_total_usd"]),
                                        p["label"].lower()))

    return {
        "window": window,
        "window_seconds": seconds,
        "window_fraction_30d": round(window_fraction_30d, 4),
        "totals": {
            "implied_usd": round(grand_implied, 4),
            "actual_usd":  round(grand_actual, 4),
        },
        "providers": providers_out,
    }


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--window", default="24h", choices=list(WINDOWS))
    args = parser.parse_args()
    try:
        out = build(args.window)
    except ValueError as e:
        print(json.dumps({"ok": False, "error": str(e)}))
        return 1
    json.dump(out, sys.stdout, indent=2, default=str)
    sys.stdout.write("\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())
