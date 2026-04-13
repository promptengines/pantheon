# Pantheon

> **An open-source agent management system — runs, orchestrates, isolates, monitors, and pays for a roster of specialist AI Deities, while keeping aggregate token spend under $1 a day.**

[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE)

---

## What Pantheon Is

Pantheon is **infrastructure for running many agents under one roof.** Ten archetypal Deities, each with a defined domain, run as isolated agents that share a workspace, share skills, share memory, and operate under a unified budget.

Concretely, you get:

- **A pre-packaged roster** of ten Deities with real, opinionated capabilities — H_D builds and provisions, **Dzambhala operates a hedge fund** for the Principal, **Metis advises on communications and politics**, **Prometheus runs SEO/GEO and marketing**, **Thoth manages knowledge for the whole system**, **Mahakala manages security**. (Plus Hephaestus, Saraswati, Muse, Tenjin — see [`Roster.md`](Roster.md).)
- **A control-plane dashboard** ([`dashboards/pantheon/`](dashboards/pantheon/)) for managing model/provider assignments per Deity, scheduling cron-driven routines, monitoring activity, and watching costs in real time.
- **Active subscription/provider routing** that, in our production deployment, has kept aggregate token spend under **$1 / day** at run rates exceeding **100M tokens / day**. The dashboard is what enables this — it lets you reroute a Deity onto a subscription model in seconds when one provider gets expensive.
- **Docker isolation per Deity** — each agent runs in its own sandbox so it can iterate aggressively without putting the rest of the workspace at risk.
- **Six layers of memory** (more on this below) — from per-session context all the way up to a curated wiki, with a hybrid-search index across the entire corpus.
- **Shared skills** under [`skills/`](skills/) that any Deity can read, run, and improve — recursively self-improving over time.
- **A central portal** ([`portal/`](portal/)) for inter-Deity communication and Controller dispatch, with read/write access controls so no Deity can step on another's work.
- **Hermes-native, but not Hermes-required.** The Pantheon is built on the [Hermes](https://github.com/NousResearch/hermes-agent) agentic harness because Hermes is excellent at the things this system needs (gateways, Telegram presence, profile isolation, Docker sandboxing). But every Deity also ships as plain markdown — `<deity>.md` + `SOUL.md` — so you can **channel** a Deity in any agent (Claude Code, Codex, Cursor, plain Hermes default) without provisioning a profile or running a gateway.

---

## Design Philosophy

Agents are going to keep getting more powerful, faster than we expect. The right move is not to constrain them — it is to **give them ownership of well-defined domains**.

Humans work best when they think in terms of *who is responsible for what*. We don't ask "the team" to fix a security issue; we ask the security person. Pantheon brings that same mental model to AI: every Deity owns a domain, has its own workspace ("Realm"), has its own memory, has its own skills, and defers cleanly when something is outside its remit.

The Pantheon does not throttle agent capability. It **directs** it. Each Deity is encouraged to go as hard as it can inside its sanctum; the system's job is to keep them coordinated, observable, and affordable.

---

## What's Inside (the Management Layer)

### 1. Pre-packaged Deity Roster

Ten Deities, fully defined out of the box. Each Deity is an archetypal lens applied to a real operational domain:

| Deity | Real-world role |
|-------|------------------|
| **Hermetic_Demiurge (H_D)** | Builder & provisioner. Creates new Deities, manages infra, maintains the Pantheon itself. Default Hermes agent. |
| **Dzambhala** | Wealth strategist. Operates a hedge fund for the Principal — portfolio analysis, position sizing, growth engineering. |
| **Metis** | Executive communications advisor. Drafts external messages, models stakeholder dynamics, prepares meetings. |
| **Prometheus** | SEO / GEO and marketing master. GTM strategy, outreach, content optimization, revenue generation. |
| **Thoth** | Librarian & knowledge engineer. Manages institutional memory, the wiki, QMD search, documentation. |
| **Mahakala** | Security guardian. Pen-tests, dependency audits, secrets rotation, incident response. |
| **Hephaestus** | Craft, fabrication, audio production. Hands-on making. |
| **Saraswati** | Curriculum designer. Education products, adaptive learning, child-safe content. |
| **Muse** | Creative direction. Generative image / video / audio / voice; brand identity. |
| **Tenjin** | Office operations. Calendar, contracts, vendor management, books and ledger. |

Full mandates, capabilities, and constraints in [`Roster.md`](Roster.md). Identity files (`SOUL.md` + `<deity>.md`) ship in each Realm and are channelable on day one — see [`channeling.md`](channeling.md).

### 2. Dashboard — the management surface

`dashboards/pantheon/` is a single-page FastAPI app at `http://localhost:8901`. It is the operating console:

- **Model & provider routing** per Deity — chat / compression / delegation models, hot-swapped without restarting gateways
- **Cron jobs & routines** — schedule and inspect each Deity's recurring work
- **Live gateway status** — which Deities are running, uptime, memory, recent activity
- **Real-time cost telemetry** — per-Deity and aggregate token spend, broken out by model and provider, billable vs. subscription-covered
- **Doc browser** — read every key Pantheon doc in-app
- **Realm + memory inspection** — confirm SOUL/mandate are wired, see Honcho/QMD config

This dashboard is **the cost-control mechanism**. By actively routing each Deity onto whichever subscription is currently cheapest (or free), our production deployment runs at **<$1 / day** even when aggregate token throughput exceeds **100M tokens / day**. See [`model-policy.md`](model-policy.md) for the routing policy.

### 3. Docker isolation per Deity

Every Deity runs in a Docker container with explicit volume mounts:
- Read-write to `/project` (the Pantheon workspace) and to its own Realm
- **Sibling Realms mounted read-only** — a Deity cannot accidentally clobber another's sanctum
- Optional read-only mount of a host folder (e.g., `~/Desktop`) for visibility

H_D is the exception — full read-write to the entire workspace, since it is the builder. See [`AGENTS.md`](AGENTS.md) → Realm Access Policy and [`templates/docker/`](templates/docker/).

### 4. Shared, recursively self-improving skills

[`skills/`](skills/) is a shared procedure library every Deity can read. Skills are versioned markdown — workflows, recipes, reusable reasoning patterns. When a Deity discovers a better way to do something, it promotes the procedure into `skills/` and the next Deity benefits. The library compounds.

### 5. Six tiers of memory

| # | Tier | Where | What it is |
|---|------|-------|------------|
| 1 | **Session** | Hermes conversation context | Ephemeral within a session |
| 2 | **`MEMORY.md`** | `~/.hermes/profiles/<deity>/memories/MEMORY.md` | Per-Deity operational knowledge |
| 3 | **`USER.md`** | `~/.hermes/profiles/<deity>/memories/USER.md` | Per-Deity model of the Principal |
| 4 | **QMD index** | local hybrid search (BM25 + vectors + LLM rerank) over the full Pantheon corpus | The retrieval layer |
| 5 | **Wiki** | [`The Library of Thoth/wiki/`](The%20Library%20of%20Thoth/wiki/) | Karpathy LLM-Wiki — Thoth's curated synthesis (raw → entities → projects/topics) |
| 6 | **Per-Deity custom systems** | Inside each Realm | Domain-specific memory each Deity invents (Thoth's dedup tracking, Dzambhala's portfolio ledger, etc.) |

Architecture & promotion rules: [`The Library of Thoth/memory/memory-architecture.md`](The%20Library%20of%20Thoth/memory/memory-architecture.md).
Full systems catalog: [`The Library of Thoth/memory/memory-systems.md`](The%20Library%20of%20Thoth/memory/memory-systems.md).

### 6. Portal — inter-Deity communication

[`portal/`](portal/) is a file-based message bus. Controller dispatches go in as `controller-dispatch-NNN.md`; Deity reports come back as `<deity>-report-NNN.md`; Deities coordinate via `<sender>-to-<receiver>-NNN.md`. The portal is git-tracked when you want institutional memory and pruneable when you don't.

### 7. Read/write access controls

Each Deity's identity establishes their write authority. Provisioned: enforced by Docker volume mounts. Channeled: enforced at the persona level by the Deity's mandate ("Mahakala does not modify code directly — files findings only"). Either way, Realms are sanctums.

---

## How to Use a Deity (Two Modes)

| Mode | What you do | Setup cost |
|------|-------------|------------|
| **Channel** | Tell any capable agent to read a Deity's `SOUL.md` + mandate, then assume the persona for the session | None — works on day one in any agent |
| **Provision** | Run `install.sh` to seed a Hermes profile per Deity; optionally add a Telegram bot | Hermes CLI + a few minutes |

**You don't have to run anything to start.** Clone the repo and open it in Claude Code / Codex / Cursor:

```bash
git clone https://github.com/promptengines/pantheon.git
cd pantheon
```

Then paste:

> *"For this session, channel **Thoth**. Read `The Library of Thoth/SOUL.md` and `The Library of Thoth/thoth.md` in full. Adopt that voice, those constraints, and that domain. Stay in that persona until I say otherwise."*

That's it — you now have Thoth. Substitute any Deity from [`Roster.md`](Roster.md). Full channeling guide: [`channeling.md`](channeling.md).

When you want a Deity running 24/7 with its own gateway, persistent memory, scheduled cron jobs, and Telegram presence, **provision** it — see the next section.

---

## Provisioning the Pantheon (Optional Upgrade)

Provisioning gives Deities their own Hermes profiles, persistent memory, and (optionally) Telegram presence.

### Prerequisites

| Tool | Why | Required? |
|------|-----|-----------|
| **Hermes CLI** | Runs each Deity as a persistent agent — [github.com/NousResearch/hermes-agent](https://github.com/NousResearch/hermes-agent) | Yes (for provisioning) |
| **Python 3.9+** | Dashboard backend, scripts | Yes |
| **Git** | Repo + credentials | Yes |
| **Docker** | Sandboxed Deity execution | Optional (recommended) |
| **Telegram bot tokens** | One per Deity you want reachable from Telegram, via `@BotFather` | Optional |
| **An LLM API key** | At least one — see [`model-policy.md`](model-policy.md) | Yes (for provisioning) |

### Three commands

```bash
# 1. Choose your Deities (default: H_D + DZ + Thoth + Metis + Mahakala)
$EDITOR config/deities.yml

# 2. Run the installer (idempotent — safe to re-run)
bash install.sh

# 3. Fill in real keys, then start gateways
$EDITOR ~/.hermes/.env              # H_D keys, default model
$EDITOR ~/.hermes/profiles/*/.env   # per-Deity bot tokens (only if you want Telegram)
hermes gateway                      # H_D
hermes gateway --profile <name> &   # any other Deity
bash dashboards/pantheon/run.sh     # open the management dashboard
```

The installer:

1. Verifies prerequisites.
2. Confirms `~/.hermes/` exists; offers to run `hermes setup` if not.
3. For every Deity in `config/deities.yml`, creates `~/.hermes/profiles/<name>/` with `config.yaml`, `.env`, `SOUL.md`, and `cron/` — **never overwriting** existing config.
4. Runs [`scripts/verify.sh`](scripts/verify.sh) to confirm wiring (38 checks).
5. Offers to launch the dashboard.

**Anything you don't provision is still channelable.** A common pattern: provision the four or five Deities you'll use heavily (so they can run autonomously and accumulate persistent memory) and channel the rest as needed.

### Agent-driven install

Pantheon runs on Hermes, so Hermes can install Pantheon for you. Once you have the Hermes CLI, `cd` into this repo and run `hermes`, then say:

> *"Set up the Pantheon on this machine by following the procedure in README.md."*

H_D will run `install.sh`, ask you for keys when needed, and bring up the dashboard. Any other code-aware overseer agent (Claude Code, Codex, Cursor, etc.) can do the same.

For a deeper provisioning walkthrough — environment variables, model configuration, Docker tuning, recovery — see [`SETUP.md`](SETUP.md).

---

## Document Hierarchy

The Pantheon is held together by a four-level document hierarchy. Lower levels never override higher ones.

| Level | File | Purpose |
|-------|------|---------|
| 1 | [`monad.md`](monad.md) | Absolute ground truth — one sentence. Supersedes all. |
| 2 | [`pantheon.md`](pantheon.md) | What Pantheon is and how it operates. |
| 3 | `<deity>.md` | Each Deity's mandate, domain, archetype. |
| 4 | `SOUL.md` | Hermes gateway persona (or channeling persona) — loaded fresh each message. |

---

## Documentation Map

**Foundations**
- [`monad.md`](monad.md) — ground truth (one sentence)
- [`pantheon.md`](pantheon.md) — what Pantheon is
- [`Roster.md`](Roster.md) — every Deity, their archetype, role, realm, capabilities
- [`Realms.md`](Realms.md) — Realm → Deity mapping

**How to use a Deity**
- [`channeling.md`](channeling.md) — zero-install path; channel a Deity in any agent
- [`SETUP.md`](SETUP.md) — full provisioning track (Hermes profiles + Telegram)
- [`deity-setup.md`](deity-setup.md) — how to create a brand-new Deity

**Operating rules**
- [`AGENTS.md`](AGENTS.md) — rules every Deity follows (loaded inside Docker)
- [`OVERSEER.md`](OVERSEER.md) — Controller / overseer instructions
- [`hermes-how-to.md`](hermes-how-to.md) — Hermes runtime mechanics
- [`hermes-model-resolution.md`](hermes-model-resolution.md) — how providers resolve at startup

**Configuration**
- [`model-policy.md`](model-policy.md) — model registry, selection priority, change log
- [`templates/`](templates/) — config / env / SOUL / Docker templates
- [`config/deities.yml`](config/deities.yml) — declarative provisioning set

**Knowledge & Memory**
- [`The Library of Thoth/`](The%20Library%20of%20Thoth/) — institutional knowledge base
- [`The Library of Thoth/memory/memory-architecture.md`](The%20Library%20of%20Thoth/memory/memory-architecture.md) — six-tier memory model
- [`The Library of Thoth/memory/memory-systems.md`](The%20Library%20of%20Thoth/memory/memory-systems.md) — catalog of every memory system
- [`The Library of Thoth/wiki/`](The%20Library%20of%20Thoth/wiki/) — Karpathy LLM-Wiki scaffold
- [`honcho-setup.md`](honcho-setup.md) — cross-session user modeling
- [`qmd-setup.md`](qmd-setup.md) — hybrid search engine

**Tools**
- [`install.sh`](install.sh) — bootstrap installer
- [`scripts/provision-deity.sh`](scripts/provision-deity.sh) — per-Deity provisioner
- [`scripts/verify.sh`](scripts/verify.sh) — post-install verification
- [`dashboards/pantheon/`](dashboards/pantheon/) — control-plane dashboard

---

## Contributing

Contributions welcome. See [`CONTRIBUTING.md`](CONTRIBUTING.md).

Before pushing: `bash scripts/scrub-check.sh` — fails if personal data leaks.

When adding a new Deity, also update:
- [`Roster.md`](Roster.md), [`Realms.md`](Realms.md), [`config/deities.yml`](config/deities.yml)
- [`scripts/provision-deity.sh`](scripts/provision-deity.sh) (`lookup_deity` case)
- [`scripts/verify.sh`](scripts/verify.sh) (realm folder check list)
- [`dashboards/pantheon/scripts/status.py`](dashboards/pantheon/scripts/status.py) (`META` table)

---

## License

MIT — see [`LICENSE`](LICENSE).

Built on [Hermes](https://github.com/NousResearch/hermes-agent) by Nous Research.
