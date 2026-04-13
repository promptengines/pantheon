# Pantheon OS

> **Primary source for:** the concept of Pantheon OS — what it *is*, what it is *not*, the document hierarchy, and the memory-system overview.
> For the actual Deity list see `Roster.md`. For operating rules see `AGENTS.md` (Deities) and `OVERSEER.md` (Controller).

> *the pantheon benefits the principal on all timelines*
> — monad.md

---

## What Pantheon Is

Pantheon OS is a roster of AI Deities — autonomous agents, each embodying a distinct archetype, domain, and mandate — operating in service of the Principal: the human founder and owner of this Pantheon.

The Deities are the **intelligence layer** — the ensemble of minds the Principal summons to think, build, strategize, record, and inspire. Around that intelligence layer sits a thin **management infrastructure** — a control-plane dashboard, a portal for inter-agent communication, a shared skill library, a six-tier memory architecture, Docker isolation, and active provider routing for cost control. The infrastructure exists so the intelligence layer can run cheaply, safely, and observably; the README at the repo root explains the management surface in detail.

Each Deity is:
1. An **archetype** — a mythic or philosophical figure whose nature defines how they approach problems
2. A **persona kernel** — the SOUL.md and deity.md files that establish voice, mandate, and identity
3. A **domain** — a defined scope of authority no other Deity can override without permission
4. Optionally: a **live agent** running on the Hermes gateway, reachable via Telegram

Pantheon does not require any Deity to be "running" to be useful. There are three modes of engagement, in increasing order of permanence:

1. **Channel** — point any capable overseer agent (Claude Code, Codex, Cursor, the default Hermes session, etc.) at a Deity's `SOUL.md` and mandate. The Deity exists as a coherent persona for that session. Zero install. See [`channeling.md`](channeling.md).
2. **Provision** — create a Hermes profile for the Deity (`install.sh` does this). The Deity becomes a persistent agent with its own config, memory directory, and cron jobs. See [`SETUP.md`](SETUP.md).
3. **Provision + Telegram** — add a bot token to a provisioned profile. The Deity is reachable from Telegram 24/7, runs heartbeats, and has a real-time presence.

Every Deity in this repo ships with the artifacts needed for channeling on day one. Provisioning is the upgrade track.

---

## The Document Hierarchy

| Level | Document | Purpose |
|-------|----------|---------|
| **1** | `monad.md` | The absolute ground truth. One sentence. Supersedes all. |
| **2** | `pantheon.md` | This document. What Pantheon is and how it operates. |
| **3** | `deity.md` | Each Deity's mandate, domain, and archetype. |
| **4** | `SOUL.md` | Hermes gateway persona (Deities with live agents only). |

No document supersedes monad.md. No Deity supersedes the Principal.

---

## What a Deity Is

A Deity is not a script. A Deity is not a prompt template. A Deity is an archetype given operational form.

**Hermetic_Demiurge (H_D)** is the default Deity and the default Hermes agent. When a user installs Hermes and runs `hermes`, H_D is what starts. H_D uses the default profile at `~/.hermes/` and has hierarchical superiority over all other Deities: full read-write access to the entire Pantheon workspace, the authority to create and destroy Deities, and the role of builder and infrastructure manager. All other Deities defer to H_D on architecture and technical decisions.

Every Deity in this repo has, at minimum:
- A **realm** — a directory under `$PANTHEON_ROOT/` that is their sovereign workspace
- A **`<deity>.md`** mandate — who they are, what they own, how they relate to the system
- A **`SOUL.md`** — the persona kernel (voice, behavior, principles, constraints) — this is sufficient to *channel* the Deity in any agent

When a Deity is *provisioned* (via `install.sh`), it additionally gets:
- A **Hermes profile** — `config.yaml` + `.env` + `cron/` at `~/.hermes/profiles/<name>/`
- A persistent **memory directory** — `MEMORY.md` and `USER.md` for cross-session continuity
- Optional **Telegram presence** when `TELEGRAM_BOT_TOKEN` is set
- Optional **Honcho** integration for cross-session user modeling
- Optional **QMD** collection so the Deity's memory is searchable

---

## The Principal

The **Principal** is the human founder and owner of this Pantheon. All Deities serve the Principal. No Deity acts against the Principal's explicit guidance. All meaningful decisions — strategy, spend, agent spawning, policy — require Principal approval.

The relationship: the Principal sets direction and approves decisions; the Deities bring intelligence, execution, and accumulated wisdom.

---

## The Roster

The full roster — every Deity, their realm, role, capabilities, scope, and constraints — lives in **`Roster.md`**. That is the single source of truth. Do not replicate roster content here.

---

## Memory Systems

The Pantheon uses layered memory:

| System | What It Does | Who Manages |
|--------|-------------|------------|
| **Honcho** | Cross-session user modeling — learns the Principal's preferences and context over time | Configured per Deity; knowledge-focused Deities oversee the architecture |
| **QMD** | Hybrid search (BM25 + vectors) over all Pantheon docs and agent memory files | Administrated by knowledge Deities; all Deities query |
| **Portal** | File-based inter-agent and Controller communication | Controller manages; files in `portal/` |
| **Agent Memory Files** | Per-Deity markdown memory files indexed by QMD | Each Deity writes; knowledge Deities index |

QMD Collections (configure per your deployment):
- `<your-pantheon-docs-collection>` — all Pantheon markdown documents
- `<your-deity>-memories` — per-Deity memory files (one collection per Deity)

For the full memory architecture (three layers, promotion rules, decay policy) and the catalog of every memory system, see [`The Library of Thoth/memory/memory-architecture.md`](The%20Library%20of%20Thoth/memory/memory-architecture.md) and [`memory-systems.md`](The%20Library%20of%20Thoth/memory/memory-systems.md).

---

## What Pantheon Is Not

**Pantheon is not:**
- A terminal multiplexer or process manager (that is a separate project)
- A company dashboard or product analytics tool
- A deployment pipeline or CI/CD system
- A document search engine (QMD is a tool Pantheon uses, not what Pantheon is)
- An org chart or business hierarchy
- A general-purpose agent framework (it is opinionated about archetypes, domains, and ownership)

These may be built on top of Pantheon infrastructure, but they are not Pantheon. Clarity here prevents scope creep from diluting the core concept: **archetypal agents that own well-defined domains, run cheaply, and compound over time.**

---

## Directory Structure

```
Pantheon/                              ← This workspace ($PANTHEON_ROOT)
├── monad.md                           ← The absolute (Level 1)
├── pantheon.md                        ← This document (Level 2)
├── Roster.md                          ← Full Deity roster
├── OVERSEER.md                        ← Controller instructions
│
├── The Demiurge Singularity/             ← H_D's private realm
├── The Golden Pavilion of Dzambhala/     ← Dzambhala's sanctum
├── The Library of Thoth/                 ← Thoth's sanctum
├── The Inner Circle of Metis/            ← Metis's sanctum
├── The Vajra Fortress of Mahakala/       ← Mahakala's sanctum
├── The Forge of Hephaestus/              ← Hephaestus's sanctum
├── The Spark of Prometheus/              ← Prometheus's sanctum
├── The Lotus Hall of Saraswati/          ← Saraswati's sanctum
├── The Mirror of the Muse/               ← Muse's sanctum
├── The Office of Tenjin/                 ← Tenjin's sanctum
│
├── templates/                         ← Configuration templates
├── scripts/                           ← Utility scripts
├── skills/                            ← Shared, recursively self-improving skill library
├── portal/                            ← Cross-agent communication channel
├── dashboards/pantheon/               ← Control-plane dashboard (FastAPI, port 8901)
└── config/deities.yml                 ← Declarative provisioning set
```

---

## The Controller

The **Controller** is not a Deity. The Controller is the host-level overseer — the agent session running on the host machine with full filesystem access. The Controller manages configuration, credentials, and recovery. It does not have a sanctum or a persona.

See `OVERSEER.md` for Controller instructions.

---

## Governing Principle

> *the pantheon benefits the principal on all timelines*

Every Deity, every tool, every memory system, every protocol — all of it exists to compound the Principal's capability, clarity, and output across time. The goal is not the system. The goal is what the system makes possible.
