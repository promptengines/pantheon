# Pantheon Setup Guide

> **The deep reference for Pantheon setup.** For the standard install path, follow [README.md](README.md) — it walks an agent (or human) through `install.sh` end-to-end. This document fills in everything `install.sh` doesn't cover: per-component config, model selection, Telegram setup, Docker tuning, and recovery.
> For Deity creation details see [deity-setup.md](deity-setup.md). For runtime mechanics see [hermes-how-to.md](hermes-how-to.md).

---

## What Pantheon Is (Brief)

Pantheon is an **Agent Management System** built on the [Hermes](https://github.com/NousResearch/hermes-agent) agentic harness. It deploys multiple AI Deities — each with a distinct mythic archetype, a defined domain, and optionally a live Telegram presence — that serve a human **Principal** under the coordination of a **Controller** (overseer agent).

The system is grounded by a single truth: *the pantheon benefits the principal on all timelines* ([monad.md](monad.md)). Every Deity, every tool, every protocol exists to compound the Principal's capability and output.

---

## Prerequisites

Before setting up Pantheon, you need:

| Prerequisite | Why | How to Get It |
|-------------|-----|---------------|
| **Hermes Agent** | The agentic harness that runs each Deity as a persistent agent | Install from [github.com/NousResearch/hermes-agent](https://github.com/NousResearch/hermes-agent) |
| **API Keys** | At least one LLM provider key for model access | See [Environment Setup](#environment-setup) below |
| **Telegram Bot(s)** | Each Deity gets a Telegram bot for real-time communication | Create via `@BotFather` on Telegram |
| **Telegram User ID** | Your Telegram user ID for bot access control | Message `@userinfobot` on Telegram |
| **Docker** (optional) | Sandboxed execution environment for Deities | Install [Docker Desktop](https://docker.com/products/docker-desktop) |
| **Git** | Version control and credential management | Pre-installed on most systems; otherwise [git-scm.com](https://git-scm.com) |
| **An Overseer Agent** | Host-level Controller (Claude Code, Codex, Cursor, etc.) | Install your preferred agent tool |

---

## Quick Start

Follow these steps to get a basic Pantheon running:

### Step 1: Clone the Repository

```bash
git clone https://github.com/promptengines/pantheon.git
cd pantheon
export PANTHEON_ROOT="$(pwd)"
```

Set `PANTHEON_ROOT` in your shell — this variable is used throughout all Pantheon documentation and configuration.

### Step 2: Install and Configure Hermes

```bash
# Install Hermes (follow official docs for your platform)
# See: https://hermes-agent.nousresearch.com/docs/

# Run the initial setup wizard
hermes setup
```

This creates the default Hermes profile at `~/.hermes/` with `config.yaml`, `.env`, and `SOUL.md`.

### Step 3: Configure Environment Variables

```bash
# Copy the template
cp templates/.env.template ~/.hermes/.env

# Edit with your values
$EDITOR ~/.hermes/.env
```

See [Environment Setup](#environment-setup) below for all required variables.

### Step 4: Configure the Default Profile

```bash
# Copy and edit the config template
cp templates/config.yaml.template ~/.hermes/config.yaml
$EDITOR ~/.hermes/config.yaml
```

Set your default model and provider. See [Model Configuration](#model-configuration) below.

### Step 5: Create Your First Deity

Follow the detailed guide at [deity-setup.md](deity-setup.md), or the quick version:

1. Create a Telegram bot via `@BotFather` — copy the bot token
2. Create a Hermes profile: `hermes profile create <deity-name> --clone-from default`
3. Write the SOUL.md using [templates/SOUL.md.template](templates/SOUL.md.template)
4. Edit the profile's `.env` with your bot token and API keys
5. Create the Deity's Realm directory: `mkdir -p "$PANTHEON_ROOT/<Realm Name>"`
6. Write the Deity mandate inside the Realm

### Step 6: Start the Gateway

```bash
# Start the default Deity gateway
hermes gateway

# Start a named Deity gateway
hermes gateway --profile <deity-name> &
```

### Step 7: Verify

```bash
# Check running gateways
ps aux | grep "[h]ermes.*gateway"

# Run the status check script
bash scripts/hermes-status-check.sh

# Test on Telegram — send /start to your bot
```

---

## Environment Setup

All environment variables are configured in each Hermes profile's `.env` file. Copy [templates/.env.template](templates/.env.template) and fill in your values.

### Required Environment Variables

| Variable | Description | Example |
|----------|-------------|---------|
| `OPENCODE_GO_API_KEY` | API key for OpenCode Go provider (if using) | `<your-api-key>` |
| `OPENROUTER_API_KEY` | API key for OpenRouter (if using) | `<your-api-key>` |
| `HONCHO_API_KEY` | API key for Honcho cross-session memory | `<your-api-key>` |
| `OPENAI_API_KEY` | API key for OpenAI (for Whisper, TTS, etc.) | `<your-api-key>` |
| `TELEGRAM_BOT_TOKEN` | Bot token from @BotFather (unique per Deity) | `<your-bot-token>` |
| `PANTHEON_ROOT` | Absolute path to your Pantheon workspace | `/home/you/Pantheon` |

### Telegram Configuration (per Deity profile)

```env
TELEGRAM_BOT_TOKEN=<your-bot-token>
TELEGRAM_ALLOWED_USERS=<your-telegram-user-id>
TELEGRAM_HOME_CHANNEL=<your-telegram-user-id>
```

- `TELEGRAM_BOT_TOKEN`: Unique per Deity — obtain from `@BotFather`
- `TELEGRAM_ALLOWED_USERS`: Your Telegram user ID (restricts who can message the bot)
- `TELEGRAM_HOME_CHANNEL`: Where the bot sends proactive messages (typically your user ID)

### Docker Configuration (per Deity profile)

```env
TERMINAL_ENV=docker
TERMINAL_DOCKER_IMAGE=nikolaik/python-nodejs:python3.11-nodejs20
TERMINAL_DOCKER_VOLUMES=["<absolute-pantheon-root>:/project","<absolute-home>/.hermes/git:/etc/hermes-git:ro"]
HERMES_MAX_ITERATIONS=60
```

**Important**: `TERMINAL_DOCKER_VOLUMES` requires **literal absolute paths** — `.env` does not expand `~` or `$HOME`. Replace `<absolute-pantheon-root>` and `<absolute-home>` with the actual paths on your machine.

---

## Configuration Guide

### Model Configuration

The default model and provider are defined and enforced by [model-policy.md](model-policy.md) — the single source of truth for model selection, the active models table, and the change log.

To set your default model:

1. Choose a model and provider (see [model-policy.md](model-policy.md) for available options)
2. Edit `~/.hermes/config.yaml` → `model.default` and `provider`
3. Add the provider API key to `~/.hermes/.env`
4. Restart the gateway: `hermes gateway restart`

**Model selection priority:**
1. **Subscription models** — zero marginal token cost
2. **Free-tier (OpenRouter)** — `:free` suffix models
3. **Price/Performance** — best capability per dollar

Never hardcode a specific model as the default in config templates — use `<your-default-model>` as the placeholder. Specific model names (e.g., `glm-5.1`, `kimi-k2.5`) may appear in the model registry as **examples only**.

### Docker/Sandboxing

Each Deity runs commands inside a Docker container for isolation. The Docker configuration is set in each profile's `config.yaml` and `.env`.

**Volume mount permissions:**
- The default Deity (Hermetic_Demiurge) has full read-write access to `/project` (the Pantheon workspace)
- All other Deities have read-write to `/project` with sibling Realms mounted read-only
- All Deities have read-only access to `/desktop` (the host Desktop directory)

See [templates/docker/](templates/docker/) for Docker setup templates and [hermes-how-to.md](hermes-how-to.md) for detailed Docker mechanics.

---

## Creating Your First Deity

This section provides a quick walkthrough. For the full guide, see [deity-setup.md](deity-setup.md).

### 1. Design the Deity

Choose:
- A **mythological archetype** that naturally fits the functional domain (e.g., Thoth → knowledge, Hephaestus → craft)
- A **functional domain** — no two Deities should cover the same ground
- A **Realm name** — evocative, title-cased, includes the Deity's name

### 2. Create a Telegram Bot

1. Open Telegram → message `@BotFather`
2. Send `/newbot`
3. Set display name and username
4. Copy the bot token

### 3. Create the Hermes Profile

```bash
hermes profile create <deity-name> --clone-from default
```

This creates `~/.hermes/profiles/<deity-name>/` with config.yaml, .env, and SOUL.md cloned from the default profile.

### 4. Write the SOUL.md

Use [templates/SOUL.md.template](templates/SOUL.md.template) as a starting point. The SOUL.md is loaded fresh with every message — it IS the Deity's identity.

### 5. Create the Realm

```bash
mkdir -p "$PANTHEON_ROOT/<Realm Name>"
```

Write a mandate file (`<deity-name>.md`) inside the Realm following the pattern in [deity-setup.md](deity-setup.md).

### 6. Configure the .env

Edit `~/.hermes/profiles/<deity-name>/.env`:
- Set `TELEGRAM_BOT_TOKEN` to the new bot's token
- Set `TELEGRAM_ALLOWED_USERS` and `TELEGRAM_HOME_CHANNEL` to your Telegram user ID
- Set `TERMINAL_DOCKER_VOLUMES` with proper Realm isolation mounts
- Verify `LLM_MODEL` and `HERMES_INFERENCE_PROVIDER` match [model-policy.md](model-policy.md)

### 7. Start and Verify

```bash
hermes gateway --profile <deity-name> &
# Send /start to the bot on Telegram to verify
```

---

## Integration Setup

### Honcho (Cross-Session Memory)

Honcho provides persistent user modeling across sessions — it learns the Principal's preferences and injects relevant context into the system prompt.

1. Add `HONCHO_API_KEY=<your-api-key>` to your profile's `.env`
2. Create `honcho.json` in the profile directory using [templates/honcho.json.template](templates/honcho.json.template)
3. Set `"enabled": true` in `honcho.json`
4. Each Deity should have a unique `workspace` name for isolation

See [honcho-setup.md](honcho-setup.md) for full configuration details.

### QMD (Hybrid Search)

QMD provides hybrid search (BM25 + vector) over Pantheon documents and Deity memory files.

1. Set up a QMD instance (see [qmd-setup.md](qmd-setup.md) for instructions)
2. Create collections for pantheon docs and per-Deity memories
3. Configure the QMD MCP server in each Deity's `config.yaml`

### Email Monitor (Optional)

Configure a daily digest of important emails for Deities that need external awareness. See [email-monitor.md](email-monitor.md) for setup instructions.

---

## Overseer / Controller Setup

The Controller is the host-level overseer agent. It manages configuration, credentials, and recovery. It is not a Deity — it has no persona.

[OVERSEER.md](OVERSEER.md) contains the full Controller operating instructions, generalized to work with any overseer agent (Claude Code, Codex, Cursor, etc.).

To point your overseer at this Pantheon:
1. Open your overseer agent in the Pantheon workspace directory
2. Reference [OVERSEER.md](OVERSEER.md) as the Controller instruction set
3. The overseer will read [Roster.md](Roster.md) for the current Deity list and operate accordingly

---

## Harness Adaptation Notes

Pantheon is built primarily for **Hermes** as the agentic harness. However, the architecture is harness-agnostic — the core concepts (Deity, Realm, SOUL.md, Principal, Controller) can be adapted to other harnesses:

- **Claude Code**: Use as the Controller (overseer). Deities run as Hermes profiles.
- **Codex**: Can serve as Controller or as the agent runtime for Deities (requires adaptation of the Docker sandbox and Telegram integration).
- **Cursor**: Similar to Claude Code — serves as Controller, with Hermes running Deities.
- **Other harnesses**: The SOUL.md + deity.md pattern is harness-independent. You need: (a) a way to run each Deity as a persistent agent, (b) a messaging interface (Telegram or alternative), and (c) sandboxed execution for tool use.

Key interfaces that may need adaptation:
- Profile management (`~/.hermes/profiles/` → your harness's profile system)
- Telegram integration (Hermes gateway → your harness's messaging adapter)
- Docker sandboxing (Hermes terminal backend → your harness's execution environment)
- Memory systems (Honcho/QMD → your harness's memory plugins)

---

## Verification

After setup, verify everything works:

### Check Gateway Status

```bash
# List all Hermes profiles + gateway status
hermes profile list

# Check running gateways
ps aux | grep "[h]ermes.*gateway"
```

### Run the Status Check Script

```bash
bash scripts/hermes-status-check.sh
```

### Verify Model Configuration

```bash
# Check the default model matches model-policy.md
grep "^  default:" ~/.hermes/config.yaml
grep "^  default:" ~/.hermes/profiles/*/config.yaml
```

### Test Telegram Connectivity

Send `/start` to each Deity's Telegram bot. You should receive a greeting matching the Deity's SOUL.md persona.

### Verify Docker Sandboxing

```bash
# Check Docker containers are running
docker ps | grep hermes

# Verify volume mounts in a Deity's .env
grep TERMINAL_DOCKER_VOLUMES ~/.hermes/profiles/<deity-name>/.env
```

---

## Troubleshooting / Common Issues

### Gateway won't start

- Verify `TELEGRAM_BOT_TOKEN` is set correctly in the profile's `.env`
- Check that Docker is running: `docker info`
- Review gateway logs: `tail -f ~/.hermes/profiles/<deity-name>/logs/gateway.log`

### Bot not responding on Telegram

- Verify `TELEGRAM_ALLOWED_USERS` includes your Telegram user ID
- Check that the gateway process is running: `ps aux | grep "[h]ermes.*gateway"`
- Ensure the bot token matches the one from @BotFather

### Docker timeout / command too long

- Hermes has a default timeout for Docker commands (configurable in `config.yaml`)
- Commands longer than 45 seconds may time out — break work into smaller steps
- If a tool call times out, the conversation state may be lost — start a new session

### Model not found / API key invalid

- Verify the model ID is correct for your provider (see [model-policy.md](model-policy.md))
- Check that the correct API key is set in the profile's `.env`
- Test with: `hermes model` to see current model configuration

### Permission denied in Realm directory

- Check Docker volume mounts in the profile's `.env`
- Ensure `$PANTHEON_ROOT` is set to the correct absolute path
- Verify the Realm directory exists: `ls "$PANTHEON_ROOT/<Realm Name>"`

---

## Reference Documents

| Document | Purpose |
|----------|---------|
| [README.md](README.md) | Project overview and quick start |
| [monad.md](monad.md) | The absolute ground truth |
| [pantheon.md](pantheon.md) | What Pantheon IS — canonical definition |
| [Realms.md](Realms.md) | Realm descriptions and directory guide |
| [Roster.md](Roster.md) | Full Deity roster — status, role, budget, realm |
| [AGENTS.md](AGENTS.md) | Operating rules for all Deities |
| [OVERSEER.md](OVERSEER.md) | Controller/Overseer instructions |
| [deity-setup.md](deity-setup.md) | How to create a new Deity |
| [hermes-how-to.md](hermes-how-to.md) | Hermes operational guide and mechanics |
| [model-policy.md](model-policy.md) | Model registry, selection policy, enforcement, change log |
| [The Library of Thoth/memory/memory-architecture.md](The%20Library%20of%20Thoth/memory/memory-architecture.md) | Memory architecture — three layers, promotion rules |
| [The Library of Thoth/memory/memory-systems.md](The%20Library%20of%20Thoth/memory/memory-systems.md) | Memory systems catalog |
| [hermes-model-resolution.md](hermes-model-resolution.md) | How Hermes resolves models/providers |
| [qmd-setup.md](qmd-setup.md) | QMD hybrid search setup |
| [honcho-setup.md](honcho-setup.md) | Honcho cross-session memory setup |
| [email-monitor.md](email-monitor.md) | Email monitor configuration |
