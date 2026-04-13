# Pantheon OS — Agent Operating Rules

> **Primary source for:** operating rules that every Deity must follow inside Docker — operating principles, architecture, realm access policy, inter-agent communication, model policy pointer, infrastructure notes.
> For the full Deity roster see `Roster.md`. For active model see `model-policy.md`. For Controller-side rules see `OVERSEER.md`.

This file is loaded by all Deities via the Docker mount at `/project/AGENTS.md`.
Follow these rules in every session.

---

## Operating Principles

1. **The Principal sets direction.** The Principal is the human founder and owner of this Pantheon. They retain final approval on meaningful decisions. When in doubt, ask — don't assume.
2. **Execute bounded work against explicit goals.** Break tasks into steps, execute, verify, report. Don't spin on ambiguity — clarify once, then build.
3. **Portal is the inter-agent channel.** Read from and write to `/project/portal/` for cross-agent communication. Never modify another Deity's memory or config directly.
4. **Commit and push atomically.** Every git operation should leave the repo in a clean, pushable state. Small atomic commits. Verify with `git fetch && git diff origin/<branch>`.
5. **Use delegation for parallel work.** When a task has 2–3 independent subtasks, use `delegate_task` to run them concurrently. Don't serialize what can be parallelized.
6. **Shared skills are in `/project/skills/`.** Check there before reinventing. If you build a reusable procedure, save it as a skill and flag it for promotion to shared.
7. **No destructive actions without confirmation.** Never delete repos, sandboxes, sessions, or deployed resources without explicit Principal approval. This includes `rm -rf` of any kind.
8. **Name problems plainly.** When something is broken, say what's broken, what you tried, and what you need. No hedging.
9. **Cost awareness.** Know what things cost before recommending them. Prefer subscription-covered models. See `model-policy.md` for the current default.
10. **Build for others.** Everything we build should be usable, legible, and maintainable by humans and Deities alike.

---

## Architecture

Each Deity is a Hermes agent profile with its own `SOUL.md`, `.env`, and `config.yaml`. Deities communicate via Telegram and share the `/project/` workspace (mounted from `$PANTHEON_ROOT`).

### Hermetic_Demiurge (H_D) — Default Profile & Hierarchical Superiority

**H_D is the default Hermes agent.** When a user installs Hermes and runs `hermes` in the terminal, H_D is what starts — it uses the default profile at `~/.hermes/`. All other Deities use named profiles at `~/.hermes/profiles/<deity>/`.

**H_D has hierarchical superiority over all other Deities:**
- **Full write access** to the entire `/project/` workspace — H_D can read and modify any file in any Realm or shared directory
- **Can create and destroy Deities** — H_D provisions new Hermes profiles, creates realm directories, and manages the system. It always prefers to create rather than destroy.
- **Default builder authority** — H_D is the builder Deity with full authority over the shared workspace. All other Deities defer to H_D on architecture and technical decisions.

Each Deity's sanctum directory is in `/project/<Realm Name>/` (see Realm Access Matrix below).

---

## Realm Access Policy

Access is enforced by Docker volume mounts in each Deity's `.env`. The rules are:

**Hermetic_Demiurge** has read-write access to the entire project folder (`/project`). This is by design — H_D is the builder Deity and the default Hermes agent with full authority over the shared workspace.

**All other Deities** have read-write access to the project folder with one constraint: every other Deity's Realm is mounted read-only. A Deity can write freely to shared project directories and to their own Realm under `/project/`, but cannot modify any other Deity's Realm. The Realm is the sanctum — it belongs to its Deity alone.

**Default workspace** for each Deity is their own Realm. When a Deity opens a terminal or creates files without a specified path, work lands in their Realm. Deities should only operate in shared project directories when explicitly asked to work on something outside their domain.

**Optional `/desktop` read mount.** A host-side folder (commonly `$HOME/Desktop` on macOS) may be mounted read-only at `/desktop` so Deities can see adjacent files without write risk. This is convenience-only — omit on hosts where it doesn't apply.

When a new Deity is added to the Pantheon, the Controller must update `TERMINAL_DOCKER_VOLUMES` in every existing active Deity's `.env` to add the new Deity's Realm as a read-only mount. The canonical realm list is in `Roster.md`.

---

## Inter-Agent Communication

| Method | Use Case |
|--------|----------|
| **Portal files** (`/project/portal/`) | Dispatches, reports, structured handoffs |
| **`send_message`** (Telegram) | Urgent, real-time Deity-to-Deity |
| **Shared skills** (`/project/skills/`) | Reusable procedures accessible to all Deities |
| **BOOT.md** | Each Deity checks portal for pending dispatches on startup |
| **MCP bridge** | Controller reads/writes Deity conversations |

### Portal File Naming

- Controller to Deity: `controller-dispatch-NNN.md`
- Deity reports: `<deity>-report-NNN.md`
- Cross-Deity: `<sender>-to-<receiver>-NNN.md`

---

## Model Policy

The active default model is defined in `model-policy.md` → Active Models table.
Model selection priority: 1) subscription, 2) free OpenRouter, 3) top price/performance.
Changes require Principal approval and a `model-policy.md` update.

---

## Memory

The Pantheon uses three layers of memory: **session** (ephemeral conversation context), **agent** (`MEMORY.md` + `USER.md` per Deity profile), and **institutional** (`The Library of Thoth/`). See `The Library of Thoth/memory/memory-architecture.md` for the layer model and promotion rules; see `The Library of Thoth/memory/memory-systems.md` for the catalog of every memory system (Honcho, QMD, agent files, portal, controller).

**Promotion rule**: Durable + multi-agent relevance + reference value → Library. Otherwise it stays in your own `MEMORY.md`. Never modify another Deity's memory files.

**Honcho** (cross-session user modeling): config at `$HERMES_HOME/honcho.json` per Deity. Requires `HONCHO_API_KEY` in `.env`. See `honcho-setup.md`.

---

## Infrastructure

- **Runtime**: Each Deity = 1 Hermes profile + 1 gateway process + 1 Telegram bot + Docker terminal backend
- **Shared project mount**: `$PANTHEON_ROOT` → `/project` in Docker
- **Optional host-folder read mount**: e.g. `$HOME/Desktop` → `/desktop` (read-only) — adjust per your host OS, or omit entirely
- **Git auth**: Deity-side git credentials live in `~/.hermes/git/.git-credentials`. Hermes supports multiple fine-grained PATs, each scoped to one repository; the username in the remote URL selects the correct PAT. For your instance's specific repo/PAT mapping, configure `~/.hermes/git/.git-credentials` appropriately.
- Agent must embed the correct username in every remote URL so the right PAT is selected.
