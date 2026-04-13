# How-To: Hermes Agent Setup & Operations

> **Primary source for:** Hermes runtime mechanics — CLI commands, Docker terminal backend, volume mounts, git auth plumbing, Telegram integration, session management, gateway restart.
> For *which* model is active see `model-policy.md`. For Deity creation see `deity-setup.md`. For roster see `Roster.md`.

## What is Hermes?

Hermes Agent is an open-source personal AI agent by Nous Research. It runs persistently on your machine, connects to messaging platforms (Telegram, Discord, Slack, WhatsApp), and executes tasks inside sandboxed environments (Docker, Modal, SSH, etc.).

- **Repo**: https://github.com/NousResearch/hermes-agent
- **Docs**: https://hermes-agent.nousresearch.com/docs/
- **Install dir**: `~/.hermes/hermes-agent/`
- **Config dir**: `~/.hermes/`

---

## Key Commands

| Command | What it does |
|---------|-------------|
| `hermes` | Start interactive CLI chat |
| `hermes gateway` | Start messaging gateway (Telegram, Discord, etc.) |
| `hermes gateway stop` | Stop running gateway |
| `hermes gateway restart` | Restart gateway (picks up config changes) |
| `hermes gateway setup` | Interactive platform config wizard |
| `hermes model` | Switch LLM provider/model |
| `hermes setup` | Re-run full setup wizard |
| `hermes config set KEY VAL` | Set a config value |
| `hermes config edit` | Open config.yaml in editor |
| `hermes doctor` | Diagnose issues |
| `hermes update` | Update to latest version |
| `hermes cron list` | View scheduled jobs |
| `hermes pairing list` | View DM pairing codes |

---

## Architecture

```
hermes gateway (process)
    |
    +--> Telegram adapter
    +--> Discord adapter
    +--> Slack adapter
    +--> WhatsApp adapter
    |
    +--> AIAgent (run_agent.py)
           |
           +--> LLM API (OpenRouter / OpenAI / etc.)
           +--> Tool registry (tools/registry.py)
                  |
                  +--> Terminal tool --> Docker container
                  +--> File tools
                  +--> Web tools (Firecrawl)
                  +--> Browser tools (Browserbase)
                  +--> Skills system
                  +--> Memory system
```

---

## Dual-Harness Orchestration

Two agents work together:

- **Controller** (overseer agent): Runs on host Mac. Full filesystem access. Manages config, credentials, sandbox state, inter-agent communication. Always on. Can be Claude Code, Codex, Cursor, or any capable overseer.
- **Operator** (Hermetic_Demiurge / Hermes): Runs inside Docker. Sandboxed. High autonomy — multi-turn loops, code execution, git workflows, web browsing, subagent delegation.
- **Portal** (`/project/portal/` inside Docker = `$PANTHEON_ROOT/portal/` on host): Shared bidirectional channel between both agents.

---

## Config Files

| File | Purpose |
|------|---------|
| `~/.hermes/config.yaml` | Main config: model, terminal backend, personality, compression, etc. |
| `~/.hermes/.env` | API keys, tokens, secrets, env var overrides |
| `~/.hermes/SOUL.md` | Agent persona/personality (loaded fresh each message) |
| `~/.hermes/state.db` | SQLite — sessions, memory, state |
| `~/.hermes/channel_directory.json` | Platform channel registry |
| `~/.hermes/memories/MEMORY.md` | Agent's persistent memory (auto-written) |
| `~/.hermes/memories/USER.md` | Agent's user profile (auto-written) |

---

## Docker Terminal Backend

Hermes runs commands inside Docker containers for isolation. Key settings:

**In config.yaml:**
```yaml
terminal:
  backend: docker
  cwd: /project                # Working dir inside the container
  docker_image: nikolaik/python-nodejs:python3.11-nodejs20
  container_persistent: true   # Bind mounts survive container restarts
  container_cpu: 1.0
  container_memory: 5120       # MB
  container_disk: 51200        # MB
```

**In .env (volume mounts — NOT bridged from config.yaml):**
```bash
TERMINAL_DOCKER_VOLUMES=["<pantheon-root>:/project","<home>/.hermes/git:/etc/hermes-git:ro"]
```
Substitute `<pantheon-root>` and `<home>` with the literal absolute paths for your machine — `.env` does not expand `~` or `$HOME`.

**Important**: `docker_volumes` is NOT in the config.yaml-to-env bridge in `gateway/run.py`. You MUST set `TERMINAL_DOCKER_VOLUMES` in `.env` for volume mounts to work in the gateway.

### How persistence works

When `container_persistent: true`:
- `/workspace` is bind-mounted from `~/.hermes/sandboxes/docker/<task_id>/workspace/`
- `/root` is bind-mounted from `~/.hermes/sandboxes/docker/<task_id>/home/`
- Each session gets a unique task_id, so sandboxes are per-session
- Git credentials are seeded into each sandbox home via `_seed_git_config()` in `docker.py`

Custom volumes via `TERMINAL_DOCKER_VOLUMES` are mounted in EVERY container regardless of task_id.

### Security hardening (always applied)
- `--cap-drop ALL` — no Linux capabilities
- `--security-opt no-new-privileges`
- `--pids-limit 256`
- tmpfs for /tmp, /var/tmp, /run

---

## Git Auth Inside Docker

### Multi-PAT credential setup

Hermes supports multiple fine-grained PATs stored in `~/.hermes/git/.git-credentials`, each scoped to exactly one repository. The username in the remote URL determines which PAT is used:

```
https://<pat-username>@github.com/<owner>/<repo>.git
```

**Critical**: Always include the correct username when cloning or setting remotes — that's what selects the right PAT.

### How credentials reach the container

1. `_seed_git_config()` in `docker.py` copies `.gitconfig`, `.git-credentials`, and `.config/gh/` from `~/.hermes/git/` into every new sandbox home at creation time
2. `~/.hermes/git/` is also mounted read-only at `/etc/hermes-git` as a backup

### `gh` CLI

Not pre-installed in the Docker image. To use it:
```bash
apt-get update && apt-get install -y gh
```

---

## Telegram Integration

**Config** (in `.env`):
```bash
TELEGRAM_BOT_TOKEN=<your-bot-token>      # From @BotFather
TELEGRAM_ALLOWED_USERS=<your-telegram-user-id>   # Your Telegram user ID (from @userinfobot)
TELEGRAM_HOME_CHANNEL=<your-telegram-user-id>    # Where the bot sends proactive messages
```

**Start**: `hermes gateway`
**Connect**: Open Telegram, find your bot, send /start or any message.

---

## Session Management

- Sessions auto-reset after `session_reset.idle_minutes` (default: 1440 = 24h)
- Or daily at `session_reset.at_hour` (default: 4am)
- CLI and Telegram sessions are independent
- Restarting the gateway clears all active messaging sessions

---

## Restarting the Gateway

```bash
# Option 1: CLI command
hermes gateway stop && hermes gateway

# Option 2: Kill processes directly
kill <pid>    # kill both gateway PIDs
hermes gateway

# Option 3: From another terminal
hermes gateway restart
```

Find gateway PIDs: `ps aux | grep "hermes.*gateway"`

---

## Portal Workflow

Files for the user or Controller go in `/project/portal/` (inside Docker) = `$PANTHEON_ROOT/portal/` (on host).

- Agent writes → file appears on host immediately
- Controller writes → agent can read at `/project/portal/`
- Session context briefing at `/project/portal/session-context-briefing.md` — agent should read this at the start of every new conversation

---

## Known Issues & Gotchas

1. **Timeout mismatch**: `config.yaml` says `timeout: 180`, `.env` says `TERMINAL_TIMEOUT=60`. The effective timeout may be 60s. Don't run commands longer than 45s in a single tool call.
2. **400 error (missing tool output)**: If a tool call times out, its result is lost and the conversation is bricked. Start a new session.
3. **macOS Docker cannot mount files inside a bind-mounted directory**: This is why `_seed_git_config()` copies files rather than mounting them.
4. **Gateway reuse**: Sessions may reuse old task_ids — `_seed_git_config()` only copies if files don't already exist.
