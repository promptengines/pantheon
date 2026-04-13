# Hermes Model Resolution — How It Works

> **Primary source for:** the generic order-of-precedence Hermes uses to resolve which provider / model / API-key to use at CLI and Gateway startup.
> For *what's currently configured* always consult `model-policy.md` → Active Models table and the live `config.yaml` + `.env` files. This document describes *how resolution works*, not *what's set*.

---

## TL;DR

| Surface | Config Source |
|---------|---------------|
| **CLI** (`hermes` terminal) | `~/.hermes/config.yaml` + `~/.hermes/.env` (default profile, H_D) |
| **Gateway / Telegram** (H_D) | `~/.hermes/config.yaml` + `~/.hermes/.env` |
| **Gateway / Telegram** (`<deity>`) | `~/.hermes/profiles/<deity>/config.yaml` + `.env` |

> **Authoritative model state**: `model-policy.md` → Active Models table. If this doc and `model-policy.md` disagree, trust `model-policy.md`.

---

## CLI Mode (`hermes` in terminal)

### Provider Resolution

The CLI resolves its provider lazily on first use:

1. `--provider` CLI arg
2. `HERMES_INFERENCE_PROVIDER` env var
3. `config.yaml` → `model.provider` (if dict format)
4. `~/.hermes/auth.json` → `active_provider`
5. `OPENROUTER_API_KEY` or `OPENAI_API_KEY` env vars
6. Default: `"openrouter"`

### Model Resolution

```
CLI arg --model  →  LLM_MODEL env  →  OPENAI_MODEL env  →  config.yaml model  →  built-in default
```

### API Key Resolution

Each provider has its own env var:
- Codex / `openai-codex`: OAuth access token from `auth.json` (auto-refreshed)
- OpenRouter: `OPENROUTER_API_KEY` → `OPENAI_API_KEY`
- opencode-go: `OPENCODE_GO_API_KEY`
- Other providers: see `model-policy.md` for each provider's key env var

### Config Caching

The CLI caches `config.yaml` at module load time (`CLI_CONFIG = load_cli_config()`). If you change `config.yaml`, you must restart the `hermes` CLI process.

---

## Gateway Mode (Telegram / Discord / WhatsApp / Slack)

### Provider Resolution

```
HERMES_INFERENCE_PROVIDER env  →  config.yaml model.provider  →  OPENROUTER_API_KEY presence  →  default
```

### Model Resolution

```
HERMES_MODEL env  →  LLM_MODEL env  →  config.yaml model.default  →  default
```

### Config Reloading

The Gateway reloads config per message (unlike CLI which caches at startup). Changes to `config.yaml` take effect immediately without a restart. Changes to `.env` still require a gateway restart because env vars are read once at process start.

---

## Per-Deity Isolation

Every non-H_D Deity runs with `HERMES_HOME=~/.hermes/profiles/<deity>` which redirects all paths (config, env, sessions, sandboxes, memories, Honcho). Each Deity's resolution chain is rooted at its own `HERMES_HOME`.

| Component | H_D | `<deity>` |
|-----------|-----|-----------|
| HERMES_HOME | `~/.hermes/` | `~/.hermes/profiles/<deity>/` |
| Config | `~/.hermes/config.yaml` | `~/.hermes/profiles/<deity>/config.yaml` |
| Env | `~/.hermes/.env` | `~/.hermes/profiles/<deity>/.env` |
| Sessions | `~/.hermes/sessions/` | `~/.hermes/profiles/<deity>/sessions/` |
| Sandboxes | `~/.hermes/sandboxes/` | `~/.hermes/profiles/<deity>/sandboxes/` |
| Honcho | `~/.hermes/honcho.json` | `~/.hermes/profiles/<deity>/honcho.json` |

---

## Debugging

Check current state:
```bash
hermes status          # Shows provider, model, auth status
hermes doctor          # Full diagnostic
grep "^  default:" ~/.hermes/config.yaml                        # H_D
grep "^  default:" ~/.hermes/profiles/<deity>/config.yaml       # other Deities
grep "LLM_MODEL\|HERMES_INFERENCE_PROVIDER" ~/.hermes/.env
```

Force a specific provider for a single invocation:
```bash
HERMES_INFERENCE_PROVIDER=openrouter hermes
hermes --model <model-id>
```

Re-authenticate an OAuth provider (e.g., if Codex tokens expire):
```bash
hermes login
```
