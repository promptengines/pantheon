#!/usr/bin/env python3
"""
Pantheon Dashboard — Provider balances / subscription status.

Emits JSON describing every provider configured across the Deities:
- Which API keys are present in the H_D .env
- What kind of provider it is (subscription / oauth / api)
- Where we can fetch a credit balance live (currently: OpenRouter)
- Where we cannot yet (marked so the UI can show "—" instead of guessing)

Usage: python3 providers.py
"""
from __future__ import annotations

import json
import os
import sys
import urllib.request
import urllib.error
from pathlib import Path

HOME = Path.home()
HERMES_HOME = Path(os.environ.get("HERMES_HOME", HOME / ".hermes"))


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


def http_get_json(url: str, headers: dict, timeout: float = 5.0) -> dict | None:
    req = urllib.request.Request(url, headers=headers)
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            return json.loads(resp.read().decode("utf-8"))
    except (urllib.error.URLError, urllib.error.HTTPError, TimeoutError, ValueError):
        return None


# Each provider describes: how to recognise (env key), how to classify, and
# an optional `fetch_balance` function that hits a live endpoint.

def fetch_openrouter_balance(key: str) -> dict:
    """OpenRouter publishes total_credits and total_usage.
    `remaining` can be negative if the account is over-limit.
    """
    data = http_get_json(
        "https://openrouter.ai/api/v1/credits",
        {"Authorization": f"Bearer {key}"},
    )
    if not data or "data" not in data:
        return {"ok": False, "error": "no response from openrouter"}
    d = data["data"]
    total = float(d.get("total_credits", 0))
    used = float(d.get("total_usage", 0))
    return {
        "ok": True,
        "total_credits_usd": total,
        "total_used_usd": used,
        "remaining_usd": total - used,
        "over_limit": (total - used) < 0,
    }


PROVIDER_DEFS = [
    {
        "id": "openrouter", "label": "OpenRouter", "kind": "api",
        "env_key": "OPENROUTER_API_KEY", "fetch": fetch_openrouter_balance,
        "balance_endpoint": "https://openrouter.ai/api/v1/credits",
        "dashboard_url": "https://openrouter.ai/credits",
        "notes": "Pay-per-token. Live credits balance wired.",
    },
    {
        "id": "opencode-go", "label": "OpenCode Zen / Go", "kind": "subscription",
        "env_key": "OPENCODE_GO_API_KEY", "fetch": None,
        "dashboard_url": "https://opencode.ai/",
        "notes": "Monthly subscription — no public balance endpoint. Check opencode.ai dashboard for quota.",
    },
    {
        "id": "nous", "label": "NousPortal", "kind": "api",
        "env_key": None, "fetch": None,
        "dashboard_url": "https://portal.nousresearch.com/",
        "notes": "Metered API (paid Kimi etc.). OAuth-linked. ':free' models classified as Implied.",
    },
    {
        "id": "openai-codex", "label": "OpenAI Codex", "kind": "oauth",
        "env_key": None, "fetch": None,
        "dashboard_url": "https://chatgpt.com/",
        "notes": "OAuth via `hermes login`. Usage visible in ChatGPT settings.",
    },
    {
        "id": "fireworks", "label": "Fireworks AI", "kind": "api",
        "env_key": "FIREWORKS_API_KEY", "fetch": None,
        "dashboard_url": "https://fireworks.ai/account/billing",
        "notes": "Pay-per-token. Balance via fireworks.ai dashboard.",
    },
    {
        "id": "anthropic", "label": "Anthropic", "kind": "api",
        "env_key": "ANTHROPIC_API_KEY", "fetch": None,
        "dashboard_url": "https://console.anthropic.com/settings/usage",
        "notes": "Usage endpoint needs Admin API key + org ID to wire live.",
    },
    {
        "id": "openai", "label": "OpenAI", "kind": "api",
        "env_key": "OPENAI_API_KEY", "fetch": None,
        "dashboard_url": "https://platform.openai.com/usage",
        "notes": "Usage endpoint needs Admin API key + org ID to wire live.",
    },
]


def build() -> dict:
    env = read_env(HERMES_HOME / ".env")
    out = []
    for p in PROVIDER_DEFS:
        key_name = p["env_key"]
        key_val = env.get(key_name, "") if key_name else ""
        present = bool(key_val) if key_name else None  # None = N/A (OAuth)

        entry = {
            "id": p["id"],
            "label": p["label"],
            "kind": p["kind"],
            "key_env_var": key_name,
            "key_present": present,
            "notes": p.get("notes"),
            "dashboard_url": p.get("dashboard_url"),
        }
        if p["fetch"] and key_val:
            entry["balance"] = p["fetch"](key_val)
        else:
            entry["balance"] = None
        out.append(entry)

    return {"providers": out}


if __name__ == "__main__":
    json.dump(build(), sys.stdout, indent=2)
    sys.stdout.write("\n")
