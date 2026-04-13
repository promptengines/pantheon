# Deity Setup Guide

> **Primary source for:** step-by-step creation of a new Deity (profile, SOUL.md, realm, mandate, .env, Honcho, registry, gateway).
> For current Deity state (who exists, what realm, budget) see `Roster.md`. For the active model see `model-policy.md`. For runtime mechanics see `hermes-how-to.md`.

A **Deity** is a distinct intelligence within the Pantheon — an archetype with its own identity, domain, and role. A Deity exists the moment its mandate (`<deity>.md`) and persona kernel (`SOUL.md`) live in a Realm; from that point it can be **channeled** in any agent (see `channeling.md`). It becomes a *live* Deity when *provisioned* as a Hermes profile and (optionally) given a Telegram bot.

This guide covers the full creation process — both the artifacts every Deity needs to be channelable, and the additional configuration for full provisioning.

---

## What Makes a Deity

A Deity is not just a chatbot. Each Deity is:

**Required for channeling** (the minimum identity in this repo):
- **An archetype** — rooted in real mythology or spiritual tradition. Not decoration: defines the Deity's worldview, operating style, and the problems it is drawn to.
- **A role** — a distinct functional domain. No two Deities should cover the same ground.
- **A Realm** — a folder at `$PANTHEON_ROOT/<Realm Name>/` that serves as the Deity's sovereign workspace.
- **A `<deity>.md` mandate** — the founding document inside the Realm: who they are, what they own, what they defer.
- **A `SOUL.md`** — the persona kernel loaded fresh each message. This is what the Deity *is* in voice and behavior.
- **A registry entry** — a row in `Roster.md`.

**Required for provisioning** (live agent on Hermes):
- **A Hermes profile** — isolated `config.yaml`, `.env`, sessions, sandboxes, and memories at `~/.hermes/profiles/<name>/`.
- **(Optional) A Telegram bot** — the interface through which the Principal and other Deities communicate with the live agent.
- **(Optional) A Honcho workspace** — isolated cross-session user modeling, separate per Deity.
- **(Optional) A QMD memory collection** — so the Deity's `MEMORY.md`/`USER.md` are searchable.

---

## The Pantheon OS Hierarchy

```
The Principal
  └── Controller (overseer agent) — host-level, config & oversight
        ├── Hermetic_Demiurge (H_D) — builder, default Hermes agent, full authority
        │     ├── Default profile: ~/.hermes/ (runs when you type `hermes`)
        │     ├── Full write access to the entire Pantheon workspace
        │     ├── Can create and destroy Deities
        │     └── All other Deities defer to H_D on architecture and technical decisions
        ├── Dzambhala — strategy & growth                      → The Golden Pavilion of Dzambhala
        ├── Thoth — knowledge & memory                         → The Library of Thoth
        ├── Metis — executive communications                   → The Inner Circle of Metis
        ├── Muse — creative direction & generative arts        → The Mirror of the Muse
        ├── Hephaestus — craft, refactoring, fabrication       → The Forge of Hephaestus
        ├── Prometheus — venture launching & revenue            → The Spark of Prometheus
        ├── Mahakala — security & offensive testing             → The Vajra Fortress of Mahakala
        ├── Saraswati — education & curriculum                  → The Lotus Hall of Saraswati
        └── [future Deities — see Roster.md]
```

**The Principal** (the human founder and owner of this Pantheon) retains final approval on all meaningful decisions. Deities execute bounded work against explicit goals. They do not override each other, do not modify each other's memory, and do not act on behalf of the Principal without authorization.

**The Controller** (the overseer agent) is not a Deity — it is the host-level overseer. It provisions, configures, and recovers Deities. It does not operate inside Docker. This role can be filled by Claude Code, Codex, Cursor, or any other capable overseer agent.

**Hermetic_Demiurge (H_D)** is the **default Hermes agent** — it uses the `~/.hermes/` default profile and runs when you type `hermes` in the terminal. H_D has **hierarchical superiority** over all other Deities: full read-write access to the entire Pantheon workspace, the authority to create and destroy Deities, and the role of builder and infrastructure manager. All other Deities defer to H_D on architecture and technical decisions.

**Other Deities** operate inside Docker sandboxes, communicate via Telegram, and coordinate through the portal (`/project/portal/`). Each has write access to their own Realm and shared project directories, with sibling Realms mounted read-only.

---

## Archetype Principles

When designing a new Deity's archetype:

1. **Choose mythology intentionally.** The archetype should naturally match the functional domain. Thoth (scribe of the gods) → knowledge/documentation. Prometheus (fire-bringer) → prototype ignition. The mythology should *explain* the role, not just decorate it.

2. **Cross-cultural diversity strengthens the Pantheon.** The starter roster draws from Gnostic, Buddhist, Egyptian, Greek, and Jewish traditions. This is intentional — the Pantheon is not a single mythology, it is a synthesis.

3. **No two Deities have the same archetype or domain.** If a Deity you're designing overlaps significantly with an existing one, either sharpen the differentiation or reconsider whether it's needed.

4. **The archetype should inform the SOUL.md voice.** Thoth speaks with the patience of eternity. H_D speaks with the urgency of a builder. Dzambhala speaks with the eye of someone counting leverage. Metis speaks with the precision of someone who knows exactly what to say and to whom.

**Existing archetypes for reference:**

| Deity | Tradition | Archetype | Why it fits |
|-------|-----------|-----------|-------------|
| Hermetic_Demiurge | Gnostic | Benevolent world-creator | Builds material worlds for souls to inhabit — code as creation |
| Dzambhala | Buddhist | Wealth deity of abundance | Transforms effort into compounding value, finds leverage |
| Thoth | Egyptian | Scribe of the gods, wisdom | Knowledge, memory, documentation — he records everything |
| Metis | Greek | Cunning intelligence, deep counsel | Strategic communications, political intelligence — outmaneuver through words |
| Prometheus | Greek | Fire-bringer, Titan | Prototype ignition — steals capability from the gods for humanity |
| Golem | Jewish | Animated clay, tireless servant | Scheduled operations — reliable, repetitive, no improvisation |
| Kali | Hindu | Time, transformation, dissolution | Radical refactoring — destroys what must end so new things can begin |
| Anansi | West African | Spider trickster, story weaver | Intelligence gathering — outsmarts giants by asking the right questions |

---

## Step 1 — Design the Deity

Before creating any files, answer these questions:

| Question | Why it matters |
|----------|---------------|
| What is the mythological archetype? | Defines identity, voice, and worldview |
| What functional domain does this Deity own? | Ensures no overlap with existing Deities |
| Which ventures will this Deity operate on? | Grounds it in the actual portfolio |
| What is its relationship to H_D, DZ, Thoth? | Clarifies boundaries and collaboration |
| What does it need Principal approval for? | Defines its constraint envelope |
| What is the Realm name? | Evocative, fits the mythology |

**Realm names follow a convention** — they are evocative, title-cased, and include the ruling Deity's name (possessive or "of <Deity>" form). Every Realm belongs to exactly one Deity and is named so the ownership is unambiguous.

For the current list of Realm names see `Roster.md` → Pantheon Summary table. Do not duplicate realm names here — if they change, `Roster.md` updates first.

Register the design decision in `Roster.md` (under **Future Deities** if not yet ready to ship full mandate + SOUL; otherwise add a full entry in the main catalog).

---

## Step 2 — Create a Telegram Bot

1. Open Telegram → message `@BotFather`
2. Send `/newbot`
3. Display name: something evocative (e.g. `Thoth — Keeper of the Tablets`)
4. Username: `@<Name>_bot` (choose your own naming convention)
5. Copy the bot token — needed in Step 5

---

## Step 3 — Create the Hermes Profile

```bash
hermes profile create <deity-name> --clone-from default
```

This creates `~/.hermes/profiles/<deity-name>/` with config.yaml, .env, and SOUL.md cloned from H_D (the most complete base profile).

A wrapper script is also created at `~/.local/bin/<deity-name>`.

**Profile naming convention**: lowercase, single word or hyphenated (e.g. `thoth`, `dzambhala`, `muse`, `tathagata`)

---

## Step 4 — Write the SOUL.md

Replace the cloned SOUL.md at `~/.hermes/profiles/<deity-name>/SOUL.md`. See `templates/SOUL.md.template` for a complete template with all required sections.

The SOUL.md is loaded fresh with every message. It IS the Deity's identity — write it as the Deity's self-description, not a description of the Deity.

---

## Step 5 — Create the Realm

Each Deity has a **Realm** — a dedicated directory at `$PANTHEON_ROOT/<Realm Name>/` (mounted as `/project/<Realm Name>/` inside Docker). The Realm is the Deity's sovereign workspace. No other Deity modifies files inside another's Realm without explicit permission.

```bash
mkdir -p "$PANTHEON_ROOT/<Realm Name>"
```

**Examples:**

| Deity | Realm path |
|-------|------------|
| Hermetic_Demiurge | `$PANTHEON_ROOT/The Demiurge Singularity/` |
| Dzambhala | `$PANTHEON_ROOT/The Golden Pavilion of Dzambhala/` |
| Thoth | `$PANTHEON_ROOT/The Library of Thoth/` |
| Metis | `$PANTHEON_ROOT/The Inner Circle of Metis/` |
| Muse | `$PANTHEON_ROOT/The Mirror of the Muse/` |
| Hephaestus | `$PANTHEON_ROOT/The Forge of Hephaestus/` |

The Realm contains:
- `<deity-name>.md` — the Deity's mandate document (see Step 6)
- Domain-specific subdirectories as needed (e.g. `protocols/`, `lab-notes/`, `skills/`)

**Note**: H_D (the default profile) has its own Realm — `The Demiurge Singularity/` — *and* has read-write access to the entire `/project/` mount. All other Deities have write to `/project/` with every other Realm mounted read-only; the Deity's own Realm is their default working directory.

---

## Step 6 — Write the Deity Mandate (<deity-name>.md)

Create `<deity-name>.md` inside the Realm directory. This document defines the Deity's domain scope, relationships, and ground truths within their Realm.

```markdown
# <DeityName> — Deity of <Domain>

## Sovereign Domain

The **<Realm Name>** is the exclusive domain of <DeityName> within the Pantheon OS.
This is sacred ground — <one-line description of what the Realm governs>.

No other Deity shall author, modify, or delete documents within this realm without
<DeityName>'s explicit permission.

---

## Who Is <DeityName>

<2-3 paragraphs: mythological identity + Pantheon role. Write in the Deity's voice
as much as possible.>

---

## Domain Scope

### <Area 1>
- <what this means>
- <what this means>

### <Area 2>
- <what this means>
- <what this means>

---

## Relationship to Other Deities

| Deity | Relationship |
|-------|-------------|
| **The Principal** | <how this Deity serves the Principal> |
| **Hermetic_Demiurge (H_D)** | <relationship> |
| **Dzambhala (DZ)** | <relationship> |
| **Thoth** | <relationship> |

---

## Ground Truths

1. **<truth 1>** — <explanation>
2. **<truth 2>** — <explanation>
3. **<truth 3>** — <explanation>

---

## File Organization

\```
<Realm Name>/
├── <deity-name>.md              # This document — mandate
├── <subdir-1>/                  # <purpose>
├── <subdir-2>/                  # <purpose>
└── ...
\```

---

*Established by <DeityName>, <epithet>.*
*Last updated: <date>*
```

---

## Step 7 — Configure the .env

Edit `~/.hermes/profiles/<deity-name>/.env`. Key settings to verify/set:

```bash
# Telegram — MUST be unique per Deity
TELEGRAM_BOT_TOKEN=<your-bot-token>
TELEGRAM_ALLOWED_USERS=<your-telegram-user-id>
TELEGRAM_HOME_CHANNEL=<your-telegram-user-id>

# Model — always check model-policy.md for the current default + provider before setting.
# Do NOT hardcode a model here; look up `model-policy.md` → Active Models table.
LLM_MODEL=<see model-policy.md>
HERMES_INFERENCE_PROVIDER=<see model-policy.md>

# Docker — these must be present (not bridged from config.yaml)
TERMINAL_ENV=docker
TERMINAL_DOCKER_IMAGE=nikolaik/python-nodejs:python3.11-nodejs20
TERMINAL_DOCKER_VOLUMES=["$PANTHEON_ROOT:/project","$HOME/.hermes/git:/etc/hermes-git:ro"]
HERMES_MAX_ITERATIONS=60

# Sandbox isolation — unique per Deity
TERMINAL_SANDBOX_DIR=$HOME/.hermes/profiles/<deity-name>/sandboxes
```

---

## Step 8 — Configure Honcho

Create `~/.hermes/profiles/<deity-name>/honcho.json`:

```json
{
  "enabled": false,
  "workspace": "<deity-name>",
  "aiPeer": "hermes",
  "memoryMode": "hybrid",
  "recallMode": "hybrid",
  "writeFrequency": "async",
  "saveMessages": true,
  "sessionStrategy": "per-repo",
  "dialecticReasoningLevel": "low",
  "dialecticMaxChars": 800
}
```

Set `"enabled": true` once `HONCHO_API_KEY` is in the `.env`. Each Deity has a unique `workspace` name — this keeps their user models isolated.

Adjust `dialecticReasoningLevel` per Deity role — knowledge-focused Deities like Thoth benefit from `"medium"` while action-focused Deities can stay at `"low"`.

---

## Step 9 — Register in the Roster

### 9a. Roster.md

Add a full entry to `Roster.md` (move out of **Future Deities** if it lived there during design):
- Fill in: archetype, role, realm, scope, capabilities, constraints
- Include the **Realm** name (e.g. `The Library of Thoth` → `$PANTHEON_ROOT/The Library of Thoth/`)
- Add the profile path under "Profile (if provisioned)" so users know where the Hermes profile lives when they choose to provision

Also update the **Pantheon Summary** table at the bottom of Roster.md with the new Deity's row.

### 9b. AGENTS.md

Ensure the Deity is covered by the generic operating rules. No per-Deity section is required in `AGENTS.md` — all Deities follow the same operating principles.

---

## Step 10 — Start the Gateway

```bash
HERMES_HOME=$HOME/.hermes/profiles/<deity-name> \
  nohup hermes gateway \
  > /tmp/<deity-name>-gateway.log 2>&1 &

echo "<DeityName> gateway PID: $!"
```

Verify:
```bash
tail -f ~/.hermes/profiles/<deity-name>/logs/gateway.log
# Expect: "✓ telegram connected" and "Gateway running with 1 platform(s)"
```

---

## Step 11 — Verify

```bash
hermes profile list          # All profiles + gateway status

# Check model
grep "LLM_MODEL\|HERMES_INFERENCE" ~/.hermes/profiles/<deity-name>/.env

# Check bot is reachable
# Send /start to the new Telegram bot
```

---

## Operational Rules for All Deities

These rules flow from the Pantheon OS Constitution and cannot be overridden by a Deity:

1. **The Principal is supreme.** All Deities report to the Principal. No Deity acts against explicit Principal guidance.
2. **Deities do not modify each other's memory.** Memory sovereignty is absolute.
3. **Portal is the only inter-agent channel.** `$PANTHEON_ROOT/portal/` = `/project/portal/` inside Docker.
4. **Config changes flow through the Controller.** Deities request via portal; Controller executes.
5. **No destructive actions without Principal confirmation.** Deleting repos, data, deployed resources — always ask first.
6. **Skills before reinvention.** Check `/project/skills/` before building something new.
7. **Cost awareness.** Know what things cost. Track usage on per-token providers.

---

## Quick Reference: Profile Commands

```bash
hermes profile list                                # List all profiles + status
hermes profile create <name> --clone-from default  # Create new profile
hermes profile show <name>                         # Show profile details
hermes profile rename <old> <new>                  # Rename
hermes profile export <name> archive.zip           # Backup
hermes profile delete <name>                       # Delete (confirm first)
```

---

## Current Deployment

See `Roster.md` for the authoritative list of which Deities are active, provisioned, soul-ready, planned, tentative, or recommended — including profile paths, realms, and gateway status.
