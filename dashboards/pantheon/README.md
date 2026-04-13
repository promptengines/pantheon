# Pantheon Dashboard

Controller dashboard for the Pantheon OS — view and manage all Deities, their
models, activity/cost, cron jobs, and documentation from one page.

## Run locally (one command)

From the repo root:

```bash
bash dashboards/pantheon/run.sh
```

This stops any existing instance, installs FastAPI + uvicorn if needed
(one-time), starts the server on `http://localhost:8901`, waits for healthcheck,
and opens the page in your browser.

Override the port with `PANTHEON_PORT=9100 bash run.sh`.

## Stop it

```bash
bash dashboards/pantheon/stop.sh
```

## Paths are auto-detected

The backend resolves the repo root (the directory that holds `Roster.md`,
`model-policy.md`, and the deity realm folders) from its own on-disk location —
it walks two levels up from `dashboards/pantheon/`. That means you can
check out Pantheon-OSS into any directory on any machine and the dashboard
will find its own data with zero config.

Override when needed:

| Env var         | What it controls                     | Default                                           |
|-----------------|--------------------------------------|---------------------------------------------------|
| `PANTHEON_ROOT` | Repo root (docs, realms, model-policy.md)  | Auto-detected from `dashboards/pantheon/` parent  |
| `HERMES_HOME`   | Gateway/profile state                | `$HOME/.hermes`                                   |
| `MODELS_MD`     | Path to `model-policy.md`                  | `$PANTHEON_ROOT/model-policy.md`                        |
| `HERMES_BIN`    | Gateway binary used by restart       | `$HOME/.local/bin/hermes`                         |
| `PANTHEON_PORT` | HTTP port                            | `8901`                                            |

Legacy `HERMES_DESKTOP` is honored as a fallback for `PANTHEON_ROOT`.

## Convenience aliases

Point these at wherever you checked out Pantheon-OSS:

```bash
export PANTHEON_ROOT="$HOME/path/to/Pantheon-OSS"
alias pantheon='bash "$PANTHEON_ROOT/dashboards/pantheon/run.sh"'
alias pantheon-stop='bash "$PANTHEON_ROOT/dashboards/pantheon/stop.sh"'
```

Then just type `pantheon` from anywhere.

## How it works

- **Backend:** `serve.py` (FastAPI) on `127.0.0.1:8901` — localhost-only by design.
- **Frontend:** vanilla HTML/CSS/JS. If hosted remotely, the page detects
  non-localhost hostnames and calls `http://localhost:8901` from the browser,
  which only succeeds on the machine running the backend.
- **Scripts** under `scripts/`:
  - `status.py` — model stack + activity + cron + messages + deity.md
  - `providers.py` — OpenRouter balance + provider inventory
  - `policy.py` — parses `model-policy.md` for the Model Policies tab
  - `docs.py` — curated catalog of top-level docs
  - `switch-model.sh` — per-Deity model switch (writes config.yaml)
  - `apply-policy.sh` — reset to canonical default stack from `model-policy.md`
  - `restart-gateway.sh` — restart one gateway or all

## Security

Designed so the public repo leaks nothing and the running server is not
externally reachable.

- **No secrets in this repo.** Every API key (OpenRouter, OpenCode, Nous,
  Fireworks, Anthropic, Telegram) lives in `$HERMES_HOME/.env` and per-profile
  `$HERMES_HOME/profiles/*/.env` — a different filesystem location outside this
  repo. Those `.env` files are already `.gitignore`d at repo root.
- **Localhost-only server.** `serve.py` binds to `127.0.0.1` explicitly. It
  cannot be reached over the network or Wi-Fi without a tunnel.
- **No authentication needed** because of the above — anyone who reaches
  `localhost:8901` is already you on this machine.
- **Path-guarded writes.** The `deity-md` and `policy` write endpoints reject
  any path outside `$PANTHEON_ROOT` and anything that isn't a `.md` file,
  to prevent the UI from being coerced into editing unrelated files.

### If you ever tunnel this (ngrok, Tailscale funnel, Cloudflare Tunnel)

Don't — without adding auth first. A tunnel exposes the full mutation surface
(model switch, restart, deity.md write, policy edit) to whoever has the URL.
If you need remote access, use a private device-scoped tunnel (e.g. Tailscale).
