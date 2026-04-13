#!/usr/bin/env python3
"""
Pantheon Dashboard — FastAPI server.

Serves a single-page UI for viewing and managing Pantheon Deity model
configuration and gateway state. All mutations are delegated to shell/python
scripts in ./scripts/ — this file is a thin HTTP shim.

Usage:
    python3 serve.py           # http://localhost:8901
    python3 serve.py 9100      # custom port

SECURITY MODEL
--------------
This process is a CONTROL PLANE for the user's local Pantheon installation.
It reads and writes files under $HERMES_HOME (default ~/.hermes/) and
$PANTHEON_ROOT (auto-detected), and spawns local gateway processes. It has
no authentication and MUST NOT be exposed to the network.

- The uvicorn bind below (`host="127.0.0.1"`) is intentional and non-optional.
  Do NOT change it to 0.0.0.0 or any LAN-visible IP.
- No API key or secret is embedded in this repo. Keys live in $HERMES_HOME/.env,
  a separate filesystem location that is .gitignore'd and never committed.
- Path-guarded writes: /api/deity-md and /api/policy/* reject any path not
  under $PANTHEON_ROOT and not ending in `.md`.

If you need remote access, use a private tunnel that itself enforces
authentication (Tailscale device-only, Cloudflare Access). Never a public
tunnel.
"""
from __future__ import annotations

import json
import os
import subprocess
import sys
from pathlib import Path
from typing import Optional

from fastapi import FastAPI, HTTPException, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel
import uvicorn

ROOT = Path(__file__).parent
SCRIPTS = ROOT / "scripts"
STATUS_SCRIPT = SCRIPTS / "status.py"
PROVIDERS_SCRIPT = SCRIPTS / "providers.py"
SWITCH_SCRIPT = SCRIPTS / "switch-model.sh"
RESTART_SCRIPT = SCRIPTS / "restart-gateway.sh"
APPLY_POLICY_SCRIPT = SCRIPTS / "apply-policy.sh"
POLICY_READ_SCRIPT = SCRIPTS / "policy.py"
DOCS_SCRIPT = SCRIPTS / "docs.py"
BENCHMARKS_SCRIPT = SCRIPTS / "benchmarks.py"
SPEND_SCRIPT = SCRIPTS / "spend.py"
SPEND_BY_PROVIDER_SCRIPT = SCRIPTS / "spend_by_provider.py"
SPEND_TIMESERIES_SCRIPT = SCRIPTS / "spend_timeseries.py"
HEARTBEATS_SCRIPT = SCRIPTS / "heartbeats.py"

HOME = Path.home()


def _detect_pantheon_root() -> Path:
    """Auto-detect the Pantheon repo root.

    Resolution order:
      1. $PANTHEON_ROOT env var.
      2. Legacy $HERMES_DESKTOP env var.
      3. Walk up from this file looking for a sentinel (monad.md + Roster.md).
         This makes the dashboard location-independent.
      4. Last resort: parent of the dashboard directory.
    """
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
os.environ["PANTHEON_ROOT"] = str(PANTHEON_ROOT)  # propagate to child scripts
POLICY_MD = PANTHEON_ROOT / "model-policy.md"
BENCHMARKS_RUNS = Path(os.environ.get("HERMES_HOME", HOME / ".hermes")) / "benchmarks" / "runs.jsonl"

# Known presets for the cascaded Provider → Model picker. The UI groups by
# `provider`; `tier` further annotates within a provider (sub / oauth /
# free / paid). `label` is short — the provider is inferred from the group,
# so we don't repeat it on every row.
PROVIDER_META = {
    # id ordered for display — subscription first, OAuth next, pay-per-token last.
    "opencode-go":   {"label": "OpenCode Go",  "tier": "subscription", "default_base_url": "https://opencode.ai/zen/go/v1"},
    "openai-codex":  {"label": "OpenAI Codex", "tier": "oauth",        "default_base_url": ""},
    "nous":          {"label": "Nous Portal",  "tier": "oauth",        "default_base_url": "https://inference-api.nousresearch.com/v1"},
    "openrouter":    {"label": "OpenRouter",   "tier": "api",          "default_base_url": "https://openrouter.ai/api/v1"},
}

# Built-in presets. Users can append custom entries via POST /api/presets
# (persisted to USER_PRESETS_FILE) without editing this file.
BUILTIN_PRESETS = [
    # --- OpenCode Go (subscription) ---
    {"label": "GLM-5.1",       "model": "glm-5.1",      "provider": "opencode-go", "base_url": "https://opencode.ai/zen/go/v1", "tier": "sub"},
    {"label": "MiMo-V2-Pro",   "model": "mimo-v2-pro",  "provider": "opencode-go", "base_url": "https://opencode.ai/zen/go/v1", "tier": "sub"},
    {"label": "MiMo-V2-Omni",  "model": "mimo-v2-omni", "provider": "opencode-go", "base_url": "https://opencode.ai/zen/go/v1", "tier": "sub"},
    {"label": "Kimi K2.6",     "model": "kimi-k2.6",    "provider": "opencode-go", "base_url": "https://opencode.ai/zen/go/v1", "tier": "sub"},
    {"label": "Kimi K2.5",     "model": "kimi-k2.5",    "provider": "opencode-go", "base_url": "https://opencode.ai/zen/go/v1", "tier": "sub"},
    {"label": "GLM-5",         "model": "glm-5",        "provider": "opencode-go", "base_url": "https://opencode.ai/zen/go/v1", "tier": "sub"},

    # --- OpenAI Codex (OAuth — Codex SDK resolves its own endpoint) ---
    {"label": "GPT-5.4",       "model": "gpt-5.4",      "provider": "openai-codex", "base_url": "", "tier": "oauth"},
    {"label": "GPT-5.5",       "model": "gpt-5.5",      "provider": "openai-codex", "base_url": "", "tier": "oauth"},

    # --- Nous Portal (OAuth) ---
    {"label": "Kimi K2.6",     "model": "moonshotai/kimi-k2.6", "provider": "nous", "base_url": "https://inference-api.nousresearch.com/v1", "tier": "oauth"},
    {"label": "MiMo-V2-Pro",   "model": "xiaomi/mimo-v2-pro",   "provider": "nous", "base_url": "https://inference-api.nousresearch.com/v1", "tier": "oauth"},

    # --- OpenRouter (free tier) ---
    {"label": "Qwen 3.6 Plus :free",             "model": "qwen/qwen3.6-plus:free",         "provider": "openrouter", "base_url": "https://openrouter.ai/api/v1", "tier": "free"},
    {"label": "DeepSeek R2 :free",               "model": "deepseek/deepseek-r2:free",      "provider": "openrouter", "base_url": "https://openrouter.ai/api/v1", "tier": "free"},
    {"label": "Gemini 3 Flash Preview :free",    "model": "google/gemini-3-flash-preview:free", "provider": "openrouter", "base_url": "https://openrouter.ai/api/v1", "tier": "free"},

    # --- OpenRouter (pay-per-token) ---
    {"label": "Kimi K2.6",        "model": "moonshotai/kimi-k2.6",       "provider": "openrouter", "base_url": "https://openrouter.ai/api/v1", "tier": "paid"},
    {"label": "Kimi K2.5",        "model": "moonshotai/kimi-k2.5",       "provider": "openrouter", "base_url": "https://openrouter.ai/api/v1", "tier": "paid"},
    {"label": "MiniMax Text 2.7", "model": "minimax/minimax-text-2.7",   "provider": "openrouter", "base_url": "https://openrouter.ai/api/v1", "tier": "paid"},
    {"label": "DeepSeek V4",      "model": "deepseek/deepseek-v4",       "provider": "openrouter", "base_url": "https://openrouter.ai/api/v1", "tier": "paid"},
    {"label": "Claude Sonnet 4.6","model": "anthropic/claude-sonnet-4.6","provider": "openrouter", "base_url": "https://openrouter.ai/api/v1", "tier": "paid"},
]

USER_PRESETS_FILE = Path(os.environ.get("HERMES_HOME", HOME / ".hermes")) / "dashboard" / "presets.json"


def _load_user_presets() -> list[dict]:
    if not USER_PRESETS_FILE.exists():
        return []
    try:
        data = json.loads(USER_PRESETS_FILE.read_text())
        items = data.get("presets", []) if isinstance(data, dict) else data
        return [p for p in items if isinstance(p, dict)
                and p.get("model") and p.get("provider")]
    except (json.JSONDecodeError, OSError):
        return []


def _save_user_presets(items: list[dict]) -> None:
    USER_PRESETS_FILE.parent.mkdir(parents=True, exist_ok=True)
    USER_PRESETS_FILE.write_text(
        json.dumps({"presets": items}, indent=2) + "\n"
    )


def _all_presets() -> list[dict]:
    """Built-ins first, then user-added. User flag lets UI distinguish."""
    out = [{**p, "user": False} for p in BUILTIN_PRESETS]
    for p in _load_user_presets():
        out.append({**p, "user": True})
    return out


app = FastAPI(title="Pantheon Dashboard")
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)


# Dev-tool — we edit JS/CSS constantly; don't let browsers cache it.
# Without this, Firefox/Chrome hold the previous app.js across reloads and
# the UI runs against stale code (e.g. orphaned element references).
@app.middleware("http")
async def no_cache_static(request, call_next):
    response = await call_next(request)
    p = request.url.path
    if p == "/" or p.startswith("/css/") or p.startswith("/js/"):
        response.headers["Cache-Control"] = "no-store, must-revalidate"
        response.headers["Pragma"] = "no-cache"
    return response


# ─── Models ───────────────────────────────────────────────────────────────────

class SwitchRequest(BaseModel):
    profile: str
    model: str
    provider: str
    base_url: str
    restart: bool = True
    slot: str = "all"   # chat | compression | delegation | all


class RestartRequest(BaseModel):
    profile: str  # "default", named profile, or "all"


class ApplyPolicyRequest(BaseModel):
    profile: str
    restart: bool = True


class SlotSpec(BaseModel):
    model: str
    provider: str
    base_url: str = ""


class DefaultStackUpdate(BaseModel):
    chat: SlotSpec
    compression: SlotSpec
    delegation: SlotSpec


class DeityMdWrite(BaseModel):
    path: str       # absolute path returned by /api/status
    content: str


# Benchmark runs are appended as free-form JSON — the grader (human, rule
# engine, LLM judge) decides richness. No Pydantic model here; we validate
# shape at write time instead.


# ─── Script runners ───────────────────────────────────────────────────────────

def run_script(cmd: list[str], timeout: int = 30) -> dict:
    try:
        result = subprocess.run(
            cmd,
            capture_output=True,
            text=True,
            timeout=timeout,
        )
    except subprocess.TimeoutExpired:
        raise HTTPException(504, f"script timed out after {timeout}s: {' '.join(cmd)}")

    stdout = result.stdout.strip()
    stderr = result.stderr.strip()

    # Try JSON parse first; fall back to a stub.
    if stdout:
        try:
            data = json.loads(stdout)
            if result.returncode != 0 and isinstance(data, dict):
                data.setdefault("ok", False)
            return data
        except json.JSONDecodeError:
            pass

    return {
        "ok": result.returncode == 0,
        "returncode": result.returncode,
        "stdout": stdout,
        "stderr": stderr,
    }


# ─── Routes ───────────────────────────────────────────────────────────────────

@app.get("/api/status")
def get_status():
    return run_script(["python3", str(STATUS_SCRIPT)], timeout=20)


@app.get("/api/presets")
def get_presets():
    # Provider metadata is shipped alongside so the UI can build a cascaded
    # Provider → Model picker without re-deriving display labels client-side.
    presets = _all_presets()
    providers = [
        {"id": pid, **meta, "model_count": sum(1 for p in presets if p["provider"] == pid)}
        for pid, meta in PROVIDER_META.items()
    ]
    return {"presets": presets, "providers": providers}


class PresetAdd(BaseModel):
    provider: str
    model: str
    label: Optional[str] = None
    base_url: Optional[str] = None
    tier: Optional[str] = None


@app.post("/api/presets")
def post_preset(req: PresetAdd):
    """Append a user-defined preset to ~/.hermes/dashboard/presets.json.

    Provider must be in PROVIDER_META. Label defaults to model; base_url
    defaults to the provider's canonical endpoint; tier defaults to the
    provider's category ('sub' / 'oauth' / 'paid'). De-duplicates on
    (provider, model) — a second POST for the same pair is a no-op.
    """
    if req.provider not in PROVIDER_META:
        raise HTTPException(400, f"unknown provider: {req.provider}. "
                                  f"One of: {', '.join(PROVIDER_META)}")
    if not req.model.strip():
        raise HTTPException(400, "model is required")

    meta = PROVIDER_META[req.provider]
    tier_fallback = {"subscription": "sub", "oauth": "oauth", "api": "paid"}
    model = req.model.strip()
    entry = {
        "label": (req.label or "").strip() or model,
        "model": model,
        "provider": req.provider,
        "base_url": (req.base_url if req.base_url is not None else meta["default_base_url"]).strip(),
        "tier": (req.tier or tier_fallback.get(meta["tier"], "paid")).strip(),
    }

    # Refuse to shadow a built-in (keeps the UI's "current" marker accurate).
    for b in BUILTIN_PRESETS:
        if b["provider"] == entry["provider"] and b["model"] == entry["model"]:
            return {"ok": True, "already_exists": "builtin", "preset": b}

    user_items = _load_user_presets()
    for u in user_items:
        if u.get("provider") == entry["provider"] and u.get("model") == entry["model"]:
            return {"ok": True, "already_exists": "user", "preset": u}

    user_items.append(entry)
    _save_user_presets(user_items)
    return {"ok": True, "added": True, "preset": entry, "path": str(USER_PRESETS_FILE)}


@app.delete("/api/presets")
def delete_preset(provider: str, model: str):
    """Remove a user-added preset. Built-ins cannot be deleted via this API."""
    user_items = _load_user_presets()
    before = len(user_items)
    user_items = [u for u in user_items
                  if not (u.get("provider") == provider and u.get("model") == model)]
    if len(user_items) == before:
        raise HTTPException(404, "no user-added preset matched (built-ins are not deletable)")
    _save_user_presets(user_items)
    return {"ok": True, "removed": {"provider": provider, "model": model}, "remaining": len(user_items)}


@app.post("/api/switch")
def post_switch(req: SwitchRequest):
    slot = (req.slot or "all").strip() or "all"
    if slot not in ("chat", "compression", "delegation", "all"):
        raise HTTPException(400, f"slot must be one of: chat, compression, delegation, all (got {slot!r})")
    switch_result = run_script(
        ["bash", str(SWITCH_SCRIPT), req.profile, req.model, req.provider, req.base_url, slot],
        timeout=30,
    )
    restart_result: Optional[dict] = None
    if req.restart and switch_result.get("ok", False):
        restart_result = run_script(
            ["bash", str(RESTART_SCRIPT), req.profile],
            timeout=30,
        )
    return {"switch": switch_result, "restart": restart_result}


@app.post("/api/restart")
def post_restart(req: RestartRequest):
    return run_script(["bash", str(RESTART_SCRIPT), req.profile], timeout=30)


@app.get("/api/providers")
def get_providers():
    return run_script(["python3", str(PROVIDERS_SCRIPT)], timeout=15)


@app.get("/api/heartbeats")
def get_heartbeats():
    """Canonical heartbeat registry (portal/registry/heartbeats.yaml),
    grouped by profile. H_D maintains this as source-of-truth for every
    recurring autonomous task across the Pantheon — independent of whether
    each Deity's local `cron/` directory is actually wired for it."""
    return run_script(["python3", str(HEARTBEATS_SCRIPT)], timeout=5)


@app.get("/api/spend")
def get_spend(window: str = "24h"):
    """Per-Deity spend breakdown for the given window (24h | 7d | 30d).

    Drives the interactive popover on the topbar $ pill. Cheap enough to
    call on-click; no caching layer.
    """
    if window not in ("24h", "7d", "30d"):
        raise HTTPException(400, "window must be one of: 24h, 7d, 30d")
    return run_script(["python3", str(SPEND_SCRIPT), "--window", window], timeout=10)


@app.get("/api/spend/timeseries")
def get_spend_timeseries(days: int = 30):
    """Daily Actual/Implied series for sparkline rendering. One payload
    covers every Deity and every provider for the requested window."""
    if days < 1 or days > 90:
        raise HTTPException(400, "days must be between 1 and 90")
    return run_script(["python3", str(SPEND_TIMESERIES_SCRIPT), "--days", str(days)], timeout=10)


@app.get("/api/spend/by-provider")
def get_spend_by_provider(window: str = "24h"):
    """Provider-pivoted spend with subscription-cost allocation.
    Returns implied (per-token retail) and actual (flat-seat-prorated) per
    Deity within each provider, plus per-model breakdown."""
    if window not in ("24h", "7d", "30d"):
        raise HTTPException(400, "window must be one of: 24h, 7d, 30d")
    return run_script(["python3", str(SPEND_BY_PROVIDER_SCRIPT), "--window", window], timeout=10)


@app.post("/api/apply-policy")
def post_apply_policy(req: ApplyPolicyRequest):
    """DEPRECATED 2026-04-21. The "canonical default stack" concept retired
    with model-policy.md. Clients should use the per-profile switch flow
    (/api/switch → switch-model.sh) instead. Endpoint kept for backward
    compatibility — returns a deprecation notice."""
    apply_result = run_script(
        ["bash", str(APPLY_POLICY_SCRIPT), req.profile],
        timeout=10,
    )
    return {"apply": apply_result, "restart": None, "deprecated": True}


@app.get("/api/policy")
def get_policy():
    """Return model-policy.md parsed into H2 sections (rules + §11 Eligible Roster)."""
    return run_script(["python3", str(POLICY_READ_SCRIPT)], timeout=10)


@app.get("/api/docs")
def get_docs():
    """Curated catalog of important top-level Pantheon docs with metadata.
    Content is fetched via /api/deity-md (both endpoints enforce the
    same path guard: only .md files under $PANTHEON_ROOT).
    """
    return run_script(["python3", str(DOCS_SCRIPT)], timeout=10)


@app.post("/api/policy/default-stack")
def post_policy_default_stack(req: DefaultStackUpdate):
    """DEPRECATED 2026-04-21. Retired with model-policy.md — there is no longer
    a single "canonical default stack" shared by all Deities. To change a
    Deity's stack, use /api/switch (per profile). To change the policy
    rules themselves, edit model-policy.md by hand with Principal approval."""
    raise HTTPException(
        410,
        "default-stack endpoint retired 2026-04-21. Use per-profile /api/switch instead. "
        "See model-policy.md §10 for context.",
    )
    # unreachable but preserves original return shape for static analysers
    return {
        "ok": False,
        "deprecated": True,
        "applied": {
            "chat": req.chat.dict(),
            "compression": req.compression.dict(),
            "delegation": req.delegation.dict(),
        },
    }


def _guard_deity_path(path_str: str) -> Path:
    """Only allow reads/writes to .md files inside $PANTHEON_ROOT.
    Blocks path traversal so the UI can't overwrite arbitrary files.
    """
    p = Path(path_str).expanduser().resolve()
    try:
        p.relative_to(PANTHEON_ROOT)
    except ValueError:
        raise HTTPException(400, f"path must be inside {PANTHEON_ROOT}")
    if p.suffix.lower() != ".md":
        raise HTTPException(400, "only .md files allowed")
    return p


@app.get("/api/deity-md")
def get_deity_md(path: str):
    p = _guard_deity_path(path)
    if not p.exists():
        raise HTTPException(404, f"not found: {p}")
    return {
        "path": str(p),
        "content": p.read_text(),
        "size_bytes": p.stat().st_size,
        "mtime": p.stat().st_mtime,
    }


@app.post("/api/deity-md")
def post_deity_md(req: DeityMdWrite):
    p = _guard_deity_path(req.path)
    if not p.exists():
        raise HTTPException(404, f"not found: {p}")
    # Backup before writing.
    backup = p.with_suffix(f".md.bak.{int(p.stat().st_mtime)}")
    if not backup.exists():
        backup.write_text(p.read_text())
    p.write_text(req.content)
    return {
        "ok": True,
        "path": str(p),
        "backup": str(backup),
        "new_size": p.stat().st_size,
    }


# ─── Benchmarks ──────────────────────────────────────────────────────────────

@app.get("/api/benchmarks/scorecard")
def get_benchmarks_scorecard():
    return run_script(["python3", str(BENCHMARKS_SCRIPT), "scorecard"], timeout=10)


@app.get("/api/benchmarks/deity/{deity}")
def get_benchmarks_deity(deity: str):
    return run_script(["python3", str(BENCHMARKS_SCRIPT), "deity", deity], timeout=10)


@app.get("/api/benchmarks/tasks")
def get_benchmarks_tasks():
    return run_script(["python3", str(BENCHMARKS_SCRIPT), "tasks"], timeout=5)


@app.post("/api/benchmarks/runs")
async def post_benchmarks_run(req: Request):
    """Append a run record to ~/.hermes/benchmarks/runs.jsonl.

    Minimum shape: {"deity": "...", "task_id": "..."}. Everything else is
    optional. The caller (UI, CLI, automated runner) decides richness.
    `ts` and `run_id` are filled server-side if missing.
    """
    import time as _time
    record = await req.json()
    if not isinstance(record, dict):
        raise HTTPException(400, "body must be a JSON object")
    if not record.get("deity") or not record.get("task_id"):
        raise HTTPException(400, "deity and task_id are required")
    record.setdefault("ts", _time.strftime("%Y-%m-%dT%H:%M:%SZ", _time.gmtime()))
    record.setdefault(
        "run_id",
        f"{record['ts']}-{record['deity']}-{record['task_id']}-{int(_time.time() * 1000) % 10000:04d}"
    )

    BENCHMARKS_RUNS.parent.mkdir(parents=True, exist_ok=True)
    with open(BENCHMARKS_RUNS, "a", encoding="utf-8") as f:
        f.write(json.dumps(record) + "\n")

    return {"ok": True, "run_id": record["run_id"], "ts": record["ts"]}


@app.get("/")
def root():
    return FileResponse(ROOT / "index.html")


# Static mounts for CSS/JS.
app.mount("/css", StaticFiles(directory=ROOT / "css"), name="css")
app.mount("/js",  StaticFiles(directory=ROOT / "js"),  name="js")


# ─── Entry ────────────────────────────────────────────────────────────────────

def main() -> int:
    port = 8901
    if len(sys.argv) > 1:
        try:
            port = int(sys.argv[1])
        except ValueError:
            print(f"invalid port: {sys.argv[1]}", file=sys.stderr)
            return 2
    print(f"Pantheon Dashboard → http://localhost:{port}")
    uvicorn.run(app, host="127.0.0.1", port=port, log_level="info")
    return 0


if __name__ == "__main__":
    sys.exit(main())
