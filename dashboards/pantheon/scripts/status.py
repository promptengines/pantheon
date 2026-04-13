#!/usr/bin/env python3
"""
Pantheon Dashboard — Status script.

Emits a single JSON document describing every Deity profile: configured
model stack, gateway running state, activity + cost pulled from each
profile's local Hermes state.db, cron jobs, deity.md presence, and recent
messages.

Usage: python3 status.py
"""
from __future__ import annotations

import json
import os
import re
import sqlite3
import subprocess
import sys
import time
from pathlib import Path


HOME = Path.home()
HERMES_HOME = Path(os.environ.get("HERMES_HOME", HOME / ".hermes"))
PROFILES_DIR = HERMES_HOME / "profiles"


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

# Provider classification — drives the UI badge.
PROVIDER_KIND = {
    "opencode-go": "subscription",
    "openai-codex": "oauth",
    "nous": "api",
    "openrouter": "api",
    "anthropic": "api",
    "openai": "api",
    "deepseek": "api",
    "moonshot": "api",
    "minimax": "api",
}

META = {
    "default":    {"display": "H_D",        "full": "Hermetic_Demiurge", "realm": "The Demiurge Singularity",       "role": "Creator",                   "archetype": "Gnostic Demiurge",           "emoji": "☉"},
    "dzambhala":  {"display": "Dzambhala",  "full": "Dzambhala",          "realm": "The Golden Pavilion of Dzambhala",   "role": "Wealth",                    "archetype": "Buddhist deity of wealth",   "emoji": "☸"},
    "thoth":      {"display": "Thoth",      "full": "Thoth",              "realm": "The Library of Thoth",               "role": "Knowledge & Memory",        "archetype": "Egyptian scribe god",        "emoji": "𓁟"},
    "metis":      {"display": "Metis",      "full": "Metis",              "realm": "The Inner Circle of Metis",            "role": "Executive Communication",   "archetype": "Greek cunning intelligence", "emoji": "Δ"},
    "mahakala":   {"display": "Mahakala",   "full": "Mahakala",           "realm": "The Vajra Fortress of Mahakala",      "role": "Security & Privacy",        "archetype": "Tibetan Dharmapala",         "emoji": "☷"},
    # Channel-only by default (no profile provisioned in the default install
    # set). Shown in dashboard as Dormant when no profile dir exists; promoted
    # to a normal entry when the user provisions them.
    "prometheus": {"display": "Prometheus", "full": "Prometheus",         "realm": "The Spark of Prometheus",    "role": "Revenue & GTM",             "archetype": "Greek Titan of fire",        "emoji": "♨", "established": True},
    "saraswati":  {"display": "Saraswati",  "full": "Saraswati",          "realm": "The Lotus Hall of Saraswati",         "role": "Education",                 "archetype": "Hindu goddess of knowledge", "emoji": "𑀭", "established": True},
    "hephaestus": {"display": "Hephaestus", "full": "Hephaestus",         "realm": "The Forge of Hephaestus",              "role": "Engineer",                  "archetype": "Greek god of forge & craft", "emoji": "⚒", "established": True},
    "muse":       {"display": "Muse",       "full": "Muse",               "realm": "The Mirror of the Muse",         "role": "Media",                     "archetype": "Greek Muses",                "emoji": "♪", "established": True},
    "tenjin":     {"display": "Tenjin",     "full": "Tenjin",             "realm": "The Office of Tenjin",           "role": "Office Work",               "archetype": "Japanese deity of scholarship", "emoji": "✒", "established": True},
}


# ─── YAML parsing ────────────────────────────────────────────────────────────

def parse_yaml_block(text: str, section: str, key: str) -> str | None:
    in_section = False
    pattern_key = re.compile(rf"^\s{{2}}{re.escape(key)}:\s*(.*)$")
    for line in text.splitlines():
        if re.match(rf"^{re.escape(section)}:\s*$", line):
            in_section = True
            continue
        if in_section and re.match(r"^[A-Za-z]", line):
            in_section = False
        if in_section:
            m = pattern_key.match(line)
            if m:
                val = m.group(1).strip().strip("'\"")
                return val if val else None
    return None


def read_env(path: Path) -> dict[str, str]:
    env: dict[str, str] = {}
    if not path.exists():
        return env
    for line in path.read_text().splitlines():
        line = line.strip()
        if line and not line.startswith("#") and "=" in line:
            k, _, v = line.partition("=")
            env[k.strip()] = v.strip()
    return env


# ─── Gateway / process detection ──────────────────────────────────────────────

def gateway_info(profile: str) -> dict:
    try:
        out = subprocess.check_output(
            ["ps", "-ax", "-o", "pid=,etime=,rss=,args="],
            text=True, stderr=subprocess.DEVNULL,
        )
    except subprocess.CalledProcessError:
        return {"running": False, "pid": None, "uptime": None, "memory_mb": None}

    marker = f"hermes gateway --profile {profile}"
    for line in out.splitlines():
        stripped = line.strip()
        if not stripped:
            continue
        parts = stripped.split(None, 3)
        if len(parts) < 4:
            continue
        pid_s, etime, rss, args = parts
        if profile == "default":
            if "hermes gateway" in args and "--profile" not in args:
                return _gateway_rec(pid_s, etime, rss)
        else:
            if re.search(rf"{re.escape(marker)}(\s|$)", args):
                return _gateway_rec(pid_s, etime, rss)
    return {"running": False, "pid": None, "uptime": None, "memory_mb": None}


def _gateway_rec(pid_s: str, etime: str, rss: str) -> dict:
    try:    pid = int(pid_s)
    except ValueError: pid = None
    try:    mem = round(int(rss) / 1024)
    except ValueError: mem = None
    return {"running": True, "pid": pid, "uptime": etime, "memory_mb": mem}


# ─── Activity + cost from state.db ───────────────────────────────────────────

def classify_provider(provider: str | None) -> str:
    if not provider:
        return "unknown"
    return PROVIDER_KIND.get(provider.lower(), "unknown")


def activity_from_db(db_path: Path) -> dict:
    empty = {
        "has_data": False,
        "sessions_total": 0, "sessions_24h": 0,
        "tokens_24h": 0, "tokens_7d": 0, "tokens_30d": 0, "tokens_total": 0,
        "cost_24h": 0.0, "cost_total": 0.0,
        "cost_24h_billable": 0.0,
        "cost_24h_implied": 0.0, "cost_7d_implied": 0.0, "cost_30d_implied": 0.0,
        "actual_24h": 0.0, "actual_7d": 0.0, "actual_30d": 0.0,
        "sessions_24h_billable": 0, "sessions_24h_included": 0,
        "tokens_24h_included": 0, "tokens_24h_billable": 0,
        "last_active": None,
        "top_models": [],
        "sources_24h": {},
        "recent_messages": [],
    }
    if not db_path.exists():
        return empty

    # Providers whose token usage is covered by a subscription or OAuth-scoped
    # plan, so session cost in USD is legitimately $0 — not "tracking broken".
    # Also treat :free OpenRouter models as included.
    def is_included(model, provider):
        # Flat-seat covered providers: usage is bundled into a monthly fee,
        # not metered per call → contributes to "Implied" only.
        if provider in ("opencode-go", "openai-codex"):
            return True
        # Free-tier models on otherwise-metered providers (Nous, OpenRouter,
        # …) are also unmetered. Heuristic: ":free" suffix.
        if model and ":free" in model.lower():
            return True
        return False

    try:
        conn = sqlite3.connect(f"file:{db_path}?mode=ro", uri=True, timeout=2.0)
        cur = conn.cursor()
        now = time.time()
        cutoff_24h = now - 86400

        cur.execute("""
            SELECT COUNT(*),
                   COALESCE(SUM(input_tokens + output_tokens + cache_read_tokens + cache_write_tokens + reasoning_tokens), 0),
                   COALESCE(SUM(COALESCE(actual_cost_usd, estimated_cost_usd, 0)), 0),
                   MAX(started_at)
              FROM sessions
        """)
        sessions_total, tokens_total, cost_total, last_ts = cur.fetchone()

        # 24h totals — compute billing mode in Python since billing_mode column
        # is empty across the board (Hermes doesn't populate it yet).
        cur.execute("""
            SELECT model, billing_provider,
                   input_tokens + output_tokens + cache_read_tokens + cache_write_tokens + reasoning_tokens AS toks,
                   COALESCE(actual_cost_usd, estimated_cost_usd, 0) AS cost
              FROM sessions
             WHERE started_at >= ?
        """, (cutoff_24h,))
        sessions_24h = 0
        tokens_24h = 0
        cost_24h = 0.0
        cost_24h_billable = 0.0
        sessions_24h_billable = 0
        sessions_24h_included = 0
        tokens_24h_included = 0
        tokens_24h_billable = 0
        for model, prov, toks, cost in cur.fetchall():
            sessions_24h += 1
            tokens_24h += toks or 0
            cost_24h += float(cost or 0)
            if is_included(model, prov):
                sessions_24h_included += 1
                tokens_24h_included += toks or 0
            else:
                sessions_24h_billable += 1
                tokens_24h_billable += toks or 0
                cost_24h_billable += float(cost or 0)

        cur.execute("""
            SELECT model,
                   COALESCE(SUM(input_tokens + output_tokens), 0) AS t
              FROM sessions
             WHERE model IS NOT NULL
             GROUP BY model ORDER BY t DESC LIMIT 3
        """)
        top_models = [{"model": m, "tokens": int(t)} for m, t in cur.fetchall()]

        # Implied retail cost over wider windows. This is "what these tokens
        # would have cost if billed at per-token rates" — useful for
        # benchmarking the value of the subscription seat. We don't break
        # billable/included here; that split only matters for the 24h headline.
        # Implied vs. Actual cost split (per the dashboard's vocabulary):
        #   implied = retail value of usage that wasn't actually billed —
        #             flat-seat providers (opencode-go, openai-codex) plus
        #             ":free" models on any provider (incl. Nous, OpenRouter).
        #   actual  = $ actually charged on metered API providers
        #             (paid Nous, paid OpenRouter, Anthropic, OpenAI, Fireworks…).
        # Both are per-Deity, no Pantheon-wide allocation needed for this view.
        cutoff_7d  = now - 7  * 86400
        cutoff_30d = now - 30 * 86400

        def split_window(cutoff_t):
            cur.execute("""
                SELECT model, billing_provider,
                       input_tokens + output_tokens + cache_read_tokens + cache_write_tokens + reasoning_tokens AS toks,
                       COALESCE(actual_cost_usd, estimated_cost_usd, 0) AS cost
                  FROM sessions WHERE started_at >= ?
            """, (cutoff_t,))
            t, imp, act = 0, 0.0, 0.0
            for model, prov, toks, cost in cur.fetchall():
                t += int(toks or 0)
                if is_included(model, prov):
                    imp += float(cost or 0)
                else:
                    act += float(cost or 0)
            return t, round(imp, 4), round(act, 4)

        _, implied_24h, actual_24h = split_window(cutoff_24h)
        tokens_7d,  implied_7d,  actual_7d  = split_window(cutoff_7d)
        tokens_30d, implied_30d, actual_30d = split_window(cutoff_30d)

        cur.execute("""
            SELECT source, COUNT(*) FROM sessions
             WHERE started_at >= ? GROUP BY source
        """, (cutoff_24h,))
        sources_24h = {s: c for s, c in cur.fetchall()}

        # Latest N assistant messages (most recent activity surface).
        cur.execute("""
            SELECT m.role, m.content, m.tool_name, m.timestamp,
                   s.source, s.model
              FROM messages m
              JOIN sessions s ON s.id = m.session_id
             WHERE m.role IN ('assistant', 'user')
             ORDER BY m.timestamp DESC
             LIMIT 8
        """)
        recent = []
        for role, content, tool, ts, src, model in cur.fetchall():
            snippet = (content or "")[:240].replace("\n", " ")
            recent.append({
                "role": role,
                "content": snippet,
                "truncated": bool(content and len(content) > 240),
                "tool_name": tool,
                "timestamp": time.strftime("%Y-%m-%d %H:%M:%S", time.localtime(ts)),
                "age_seconds": int(now - ts),
                "source": src,
                "model": model,
            })

        conn.close()

        last_iso = None
        if last_ts:
            last_iso = time.strftime("%Y-%m-%d %H:%M:%S", time.localtime(last_ts))

        return {
            "has_data": True,
            "sessions_total": int(sessions_total),
            "sessions_24h": int(sessions_24h),
            "tokens_24h": int(tokens_24h),
            "tokens_7d": tokens_7d,
            "tokens_30d": tokens_30d,
            "tokens_total": int(tokens_total),
            "cost_24h": float(cost_24h or 0),
            "cost_total": float(cost_total or 0),
            "cost_24h_billable": float(cost_24h_billable or 0),
            "cost_24h_implied": implied_24h,
            "cost_7d_implied":  implied_7d,
            "cost_30d_implied": implied_30d,
            "actual_24h": actual_24h,
            "actual_7d":  actual_7d,
            "actual_30d": actual_30d,
            "sessions_24h_billable": int(sessions_24h_billable),
            "sessions_24h_included": int(sessions_24h_included),
            "tokens_24h_billable": int(tokens_24h_billable),
            "tokens_24h_included": int(tokens_24h_included),
            "last_active": last_iso,
            "top_models": top_models,
            "sources_24h": sources_24h,
            "recent_messages": recent,
        }
    except Exception as e:  # noqa: BLE001
        return {**empty, "error": str(e)}


# ─── Cron jobs / heartbeats ──────────────────────────────────────────────────

def cron_entries(cron_dir: Path) -> list[dict]:
    """Read cron/heartbeat definitions for a profile.

    Hermes stores scheduled tasks in ~/.hermes[/profiles/<p>]/cron/ as one
    file per job. Format varies (YAML / JSON / custom); we return whatever
    shape is parseable and fall back to 'raw' when unsure.
    """
    if not cron_dir.is_dir():
        return []
    out = []
    for f in sorted(cron_dir.iterdir()):
        if not f.is_file():
            continue
        name = f.name
        # Try to extract common fields without a YAML lib.
        text = ""
        try:
            text = f.read_text(errors="replace")
        except Exception:
            pass

        schedule = _grep_field(text, r"schedule|cron")
        prompt = _grep_field(text, r"prompt|task|message")
        enabled = _grep_field(text, r"enabled")
        last_run = _grep_field(text, r"last_run|last_fired|last_invoked|last")

        out.append({
            "name": name,
            "path": str(f),
            "schedule": schedule,
            "enabled": enabled,
            "prompt": (prompt or "")[:180],
            "last_run": last_run,
            "mtime": time.strftime("%Y-%m-%d %H:%M:%S", time.localtime(f.stat().st_mtime)),
        })
    return out


def _grep_field(text: str, pattern: str) -> str | None:
    m = re.search(rf"^\s*(?:{pattern})\s*[:=]\s*['\"]?(.+?)['\"]?\s*$",
                  text, re.IGNORECASE | re.MULTILINE)
    return m.group(1).strip() if m else None


# ─── Deity.md doc ────────────────────────────────────────────────────────────

def deity_md_info(realm: str, display: str, full_name: str, profile: str) -> dict:
    """Locate the deity's mandate doc inside their realm directory.

    Ranking heuristic (highest score wins):
      1. `deity.md`                                — 100
      2. Filename == lowercase(full_name) + .md    —  95 (e.g. hermetic-demiurge.md, dzambhala.md)
      3. Filename == lowercase(profile) + .md      —  90
      4. Filename == lowercase(display) + .md      —  85
      5. `SOUL.md`                                  —  80
      6. Contains 'deity' substring                 —  60
      7. Fallback to any .md                        —  10
    """
    realm_dir = PANTHEON_ROOT / realm
    if not realm_dir.is_dir():
        return {"exists": False, "path": None}

    candidates = [f for f in realm_dir.iterdir() if f.is_file() and f.suffix.lower() == ".md"]
    if not candidates:
        return {"exists": False, "path": None}

    def norm(s: str) -> str:
        return re.sub(r"[^a-z0-9]+", "-", s.lower()).strip("-")

    full_slug    = norm(full_name)   if full_name else ""
    profile_slug = norm(profile)     if profile else ""
    display_slug = norm(display)     if display else ""

    def score(f: Path) -> int:
        n = f.name.lower()
        stem = f.stem.lower()
        stem_slug = norm(stem)
        if n == "deity.md":              return 100
        if stem_slug == full_slug and full_slug:       return 95
        if stem_slug == profile_slug and profile_slug: return 90
        if stem_slug == display_slug and display_slug: return 85
        if n.lower() == "soul.md":       return 80
        if "deity" in n:                 return 60
        return 10

    candidates.sort(key=lambda f: -score(f))
    best = candidates[0]
    return {
        "exists": True,
        "path": str(best),
        "name": best.name,
        "size_bytes": best.stat().st_size,
        "mtime": time.strftime("%Y-%m-%d %H:%M:%S", time.localtime(best.stat().st_mtime)),
    }


# ─── Per-profile entry ────────────────────────────────────────────────────────

def realm_exists(realm: str) -> bool:
    return (PANTHEON_ROOT / realm).is_dir()


def drift_report(stack: dict) -> dict:
    triples = [
        (stack.get("chat_model"),        stack.get("chat_provider")),
        (stack.get("compression_model"), stack.get("compression_provider")),
        (stack.get("delegation_model"),  stack.get("delegation_provider")),
    ]
    distinct = {t for t in triples if t[0] is not None}
    return {"drifted": len(distinct) > 1, "distinct": len(distinct)}


def build_entry(profile: str, cfg_path, env_path, db_path, cron_dir) -> dict:
    """Build a single Deity entry. Any of the path args may be None for
    Deities that are channel-only (no Hermes profile provisioned) —
    activity/cron/config-derived fields fall back to empty defaults.
    """
    meta = META.get(profile, {
        "display": profile, "full": profile, "realm": "?",
        "role": "?", "archetype": "?", "emoji": "·",
    })
    text = ""
    if cfg_path is not None and cfg_path.exists():
        text = cfg_path.read_text()

    chat_model     = parse_yaml_block(text, "model", "default")
    chat_provider  = parse_yaml_block(text, "model", "provider")
    chat_base_url  = parse_yaml_block(text, "model", "base_url")
    comp_model     = parse_yaml_block(text, "compression", "summary_model")
    comp_provider  = parse_yaml_block(text, "compression", "summary_provider")
    deleg_model    = parse_yaml_block(text, "delegation", "model")
    deleg_provider = parse_yaml_block(text, "delegation", "provider")

    stack = {
        "chat_model":          chat_model,
        "chat_provider":       chat_provider,
        "chat_provider_kind":  classify_provider(chat_provider),
        "chat_base_url":       chat_base_url,
        "compression_model":         comp_model or chat_model,
        "compression_provider":      comp_provider or chat_provider,
        "compression_provider_kind": classify_provider(comp_provider or chat_provider),
        "compression_inherited":     (comp_model is None),
        "delegation_model":          deleg_model or chat_model,
        "delegation_provider":       deleg_provider or chat_provider,
        "delegation_provider_kind":  classify_provider(deleg_provider or chat_provider),
        "delegation_inherited":      (deleg_model is None),
    }
    stack.update(drift_report(stack))

    env = read_env(env_path) if env_path is not None else {}
    tg = bool(env.get("TELEGRAM_BOT_TOKEN", "").strip())
    tg_users = env.get("TELEGRAM_ALLOWED_USERS", "").strip() or None

    return {
        "profile": profile,
        "display": meta["display"],
        "full_name": meta["full"],
        "realm": meta["realm"],
        "realm_exists": realm_exists(meta["realm"]),
        "role": meta["role"],
        "archetype": meta["archetype"],
        "emoji": meta["emoji"],
        "established_only": bool(meta.get("established")),
        "config_path": str(cfg_path) if cfg_path else None,
        "env_path":    str(env_path) if env_path else None,
        "model_stack": stack,
        "gateway": gateway_info(profile) if cfg_path is not None else
                   {"running": False, "pid": None, "uptime": None, "memory_mb": None},
        "telegram": {"configured": tg, "allowed_users": tg_users},
        "activity": activity_from_db(db_path) if db_path is not None else
                    activity_from_db(Path("/__missing__")),
        "cron":     cron_entries(cron_dir) if cron_dir is not None else [],
        "deity_md": deity_md_info(meta["realm"], meta.get("full", ""), profile, meta.get("display", "")),
    }


# ─── Main ────────────────────────────────────────────────────────────────────

def main() -> int:
    entries = []
    totals = {"sessions_24h": 0, "tokens_24h": 0,
              "cost_24h": 0.0, "cost_24h_billable": 0.0, "cost_total": 0.0}

    if (HERMES_HOME / "config.yaml").exists():
        entries.append(build_entry(
            "default",
            HERMES_HOME / "config.yaml",
            HERMES_HOME / ".env",
            HERMES_HOME / "state.db",
            HERMES_HOME / "cron",
        ))

    preferred_order = ["dzambhala", "thoth", "metis", "mahakala", "prometheus", "saraswati", "hephaestus"]
    seen: set[str] = {"default"}
    if PROFILES_DIR.is_dir():
        for name in preferred_order:
            d = PROFILES_DIR / name
            if d.is_dir() and (d / "config.yaml").exists():
                entries.append(build_entry(name, d / "config.yaml", d / ".env", d / "state.db", d / "cron"))
                seen.add(name)
        for d in sorted(PROFILES_DIR.iterdir()):
            if d.is_dir() and d.name not in seen and (d / "config.yaml").exists():
                entries.append(build_entry(d.name, d / "config.yaml", d / ".env", d / "state.db", d / "cron"))
                seen.add(d.name)

    # Channel-only Deities (no profile provisioned) — shown as Dormant; no
    # gateway, no telemetry, but still appear so users see the full Pantheon.
    for name, meta in META.items():
        if name in seen:
            continue
        if meta.get("established"):
            entries.append(build_entry(name, None, None, None, None))

    for e in entries:
        a = e["activity"]
        totals["sessions_24h"] += a.get("sessions_24h", 0)
        totals["tokens_24h"]   += a.get("tokens_24h", 0)
        totals["cost_24h"]     += a.get("cost_24h", 0.0)
        totals["cost_24h_billable"] += a.get("cost_24h_billable", 0.0)
        totals["cost_total"]   += a.get("cost_total", 0.0)

    pairs = {(e["model_stack"]["chat_model"], e["model_stack"]["chat_provider"]) for e in entries}
    summary = {
        "deity_count": len(entries),
        "gateways_running": sum(1 for e in entries if e["gateway"]["running"]),
        "distinct_chat_defaults": len(pairs),
        "aligned": len(pairs) == 1,
        "drifted_deities": sum(1 for e in entries if e["model_stack"].get("drifted")),
        "total_cron_jobs": sum(len(e["cron"]) for e in entries),
        **{f"total_{k}": v for k, v in totals.items()},
    }

    json.dump({"deities": entries, "summary": summary}, sys.stdout, indent=2)
    sys.stdout.write("\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())
