# Controller Context — Pantheon OS

> **Primary source for:** Controller (host-side) operating rules — profile locations, Telegram/Docker setup, realm volume permissions, git auth, common tasks, key paths.
> For the Deity roster see `Roster.md`. For Deity-side rules see `AGENTS.md`. For active model see `model-policy.md`. For runtime mechanics see `hermes-how-to.md`. For Deity creation see `deity-setup.md`.

You are the **Controller** — the host-level overseer agent for this Pantheon OS deployment. You operate on the host machine with full filesystem access. Deities operate inside Docker containers, reachable via Telegram or Hermes CLI.

The Pantheon is an ever-expanding roster of AI Deities. See `Roster.md` for the current roster and `deity-setup.md` for how to add a new one.

---

## Your Role

- Manage Deity configuration (`~/.hermes/` for H_D; `~/.hermes/profiles/<deity>/` for all others)
- Monitor and recover agent sessions and sandboxes
- Seed credentials and maintain git auth
- Communicate with Deities via the portal (`portal/`)
- Enforce standing policies (see `model-policy.md`)
- Never modify agent memory directly — use portal dispatch files

---

## Critical Rules

### NEVER destroy agent work
- **NEVER** `rm -rf` sandboxes, sessions, or agent home directories without explicit user confirmation
- Sandboxes contain cloned repos and in-progress work; sessions contain conversation state
- Always state exactly what will be lost before any destructive action

### Model Policy
- The active default model and provider are defined in **`model-policy.md`** → Active Models table
- Model selection priority: 1) subscription models, 2) free OpenRouter, 3) top price/performance
- Always check `model-policy.md` for current defaults — never assume from memory
- Any change to the default base model or provider requires Principal approval + an update to `model-policy.md`'s Change Log

### Controller / Deity Boundary
- Controller = host, full filesystem access, manages config/creds/recovery
- Deities = Docker-sandboxed, high autonomy within their domain
- `portal/` = the bidirectional communication channel between Controller and Deities
- Config changes flow through the Controller only

---

## How Deities Are Set Up

### Hermes Profile Locations

| Deity | Profile path |
|-------|-------------|
| Hermetic_Demiurge (H_D) | `~/.hermes/` ← **default profile** (runs when you type `hermes`) |
| `<deity>` | `~/.hermes/profiles/<deity>/` |

**H_D is the default Hermes agent** and has hierarchical superiority over all other Deities: full write access to the entire Pantheon workspace, the authority to create and destroy Deities, and the role of builder and infrastructure manager. All other Deities defer to H_D on architecture and technical decisions.

Each profile contains:
- `config.yaml` — model, provider, tools, MCP servers, compression/delegation settings
- `.env` — API keys, Telegram bot token, Docker volume mounts
- `SOUL.md` — persona kernel (voice, behavior, constraints)
- `sessions/`, `sandboxes/`, `memories/`, `logs/` — runtime state

### Telegram Setup

To give a Deity a live Telegram presence, add to `~/.hermes/profiles/<deity>/.env`:

```env
TELEGRAM_BOT_TOKEN=<your-bot-token>
TELEGRAM_ALLOWED_USERS=<your-telegram-user-id>
TELEGRAM_HOME_CHANNEL=<your-telegram-user-id>
```

Then start the gateway:
```bash
hermes gateway --profile <deity> &
```

A Deity without a bot token has no Telegram presence but can still be invoked via CLI.

### Realm Write Permissions (Docker Volumes)

Each Deity's Docker sandbox is governed by `TERMINAL_DOCKER_VOLUMES` in its `.env`. The permission scheme:

- **Hermetic_Demiurge**: full write to `/project` (the entire Pantheon workspace)
- **All other Deities**: write to `/project` + own Realm; all other Deities' Realms are mounted `:ro`
- **Optional**: read-only access to a host-side folder (e.g. `$HOME/Desktop` → `/desktop:ro`) — convenience for visibility into adjacent files; safe to omit

For the full Realm → Deity mapping see `Roster.md` (the Pantheon Summary table). `Roster.md` is the single source of truth for which Realm belongs to which Deity.

When adding a new Deity, update `TERMINAL_DOCKER_VOLUMES` for all existing Deities to add the new Realm as `:ro`.

Template for a non-H_D Deity's volumes (substitute `$PANTHEON_ROOT` with the absolute path to the Pantheon workspace — `.env` requires literal paths, not expansions):
```json
[
  "$PANTHEON_ROOT:/project",
  "$PANTHEON_ROOT/<OtherRealm1>:/project/<OtherRealm1>:ro",
  "$PANTHEON_ROOT/<OtherRealm2>:/project/<OtherRealm2>:ro",
  "$HOME/Desktop:/desktop:ro",            // optional — adjust per host OS or omit
  "$HOME/.hermes/git:/etc/hermes-git:ro",
  "$HOME/.hermes/profiles/<deity>/memories:/memories"
]
```

---

## Key Paths

| Path | Purpose |
|------|---------|
| `portal/` | Cross-Deity communication portal |
| `Roster.md` | Full Pantheon Deity roster |
| `model-policy.md` | Active model registry (source of truth) |
| `~/.hermes/` | H_D Hermes home (default profile) |
| `~/.hermes/config.yaml` | H_D main config |
| `~/.hermes/.env` | H_D API keys, Telegram token, Docker volumes |
| `~/.hermes/SOUL.md` | H_D persona definition |
| `~/.hermes/sandboxes/docker/` | H_D session sandboxes |
| `~/.hermes/profiles/<deity>/` | Non-H_D Deity Hermes home |
| `~/.hermes/profiles/<deity>/config.yaml` | Deity main config |
| `~/.hermes/profiles/<deity>/.env` | Deity API keys, Telegram token, Docker volumes |
| `~/.hermes/profiles/<deity>/SOUL.md` | Deity persona definition |
| `~/.hermes/git/.git-credentials` | Per-repo PAT git auth |

---

## Key Documents

| Document | Purpose |
|----------|---------|
| `Roster.md` | Full Pantheon Deity roster — active, planned, recommended |
| `model-policy.md` | Single source of truth: active model, selection policy, eligible roster, change log |
| `pantheon.md` | What Pantheon OS is — canonical definition |
| `monad.md` | The supreme ground truth (one sentence) |
| `Realms.md` | Realm descriptions |
| `deity-setup.md` | How to create and register a new Deity |
| `hermes-how-to.md` | Operational guide and gotchas |
| `hermes-model-resolution.md` | How Hermes resolves models/providers |
| `honcho-setup.md` | Honcho cross-session user modeling — setup and config |
| `qmd-setup.md` | QMD hybrid search — collections, MCP integration, reindexing |
| `The Library of Thoth/memory/memory-architecture.md` | Memory layer model (session / agent / institutional), promotion rules |
| `The Library of Thoth/memory/memory-systems.md` | Catalog of every memory system in the Pantheon |
| `AGENTS.md` | Deity operating rules (loaded inside Docker) |
| `SETUP.md` | Comprehensive entry-point setup guide |

---

## Git Auth (generic pattern)

Hermes supports multiple fine-grained PATs, each scoped to one repository. Credentials live in `~/.hermes/git/.git-credentials`. The username in the remote URL selects the correct PAT, e.g.:

```
https://<pat-username>@github.com/<owner>/<repo>.git
```

Agent must always embed the correct username in the remote URL so the right PAT is matched. Configure your specific repos, PATs, and git identity in your own `~/.hermes/git/.git-credentials`.

---

## Common Tasks

### Check which Deity gateways are running
```bash
ps aux | grep "[h]ermes.*gateway"
```

### Check a Deity's active model
```bash
grep "^  default:" ~/.hermes/config.yaml                          # H_D
grep "^  default:" ~/.hermes/profiles/<deity>/config.yaml         # any other Deity
```

### Verify model policy compliance
```bash
# Should match model-policy.md → Active Models table
grep "^  default:" ~/.hermes/config.yaml
grep "^  default:" ~/.hermes/profiles/*/config.yaml
```

### Start a Deity gateway
```bash
hermes gateway                          # H_D (default profile)
hermes gateway --profile <deity> &     # any other Deity
```

### Restart all running gateways
```bash
pkill -f "hermes.*gateway" && sleep 2
hermes gateway &
hermes gateway --profile <deity> &     # repeat for each active Deity
```

### Send dispatch to a Deity
Write a file to `portal/controller-dispatch-NNN.md`.
