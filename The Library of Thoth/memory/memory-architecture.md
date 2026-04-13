# Memory Architecture

How memory works across the Pantheon — what goes where, what persists, and what decays.

---

## The Three Layers of Memory

The Pantheon operates with three distinct memory systems, each serving a different purpose:

```
┌─────────────────────────────────────────────────────────┐
│                    INSTITUTIONAL MEMORY                  │
│           The Library of Thoth (/project/The Library of  │
│           Thoth/) — persistent, shared, git-tracked,     │
│           cross-agent.                                   │
├─────────────────────────────────────────────────────────┤
│                    AGENT MEMORY                          │
│   MEMORY.md + USER.md (~/.hermes/profiles/<deity>/       │
│   memories/) — persistent, per-Deity, manually           │
│   maintained.                                            │
├─────────────────────────────────────────────────────────┤
│                    SESSION MEMORY                        │
│         Hermes conversation context (ephemeral)          │
│         + Honcho cross-session modeling (cloud)          │
│         Lost on session reset, enriched by Honcho.       │
└─────────────────────────────────────────────────────────┘
```

---

## Layer 1: Session Memory

**What it is**: The conversation context within a single Hermes session. Everything the Deity sees and says during that session.

**What it contains**:
- Current conversation turns
- Tool calls and results
- File reads and writes
- Delegation results

**Lifetime**: Ephemeral. Lost when the session ends or resets.

**Recovery**: Honcho provides cross-session continuity (see Layer 3b).

**Reset schedule**: Configurable per deployment. A common default is daily or after extended idle. Checkpointing saves recent snapshots for crash recovery, not long-term memory.

**When to promote**: If something important happened in a session, write it to `MEMORY.md` before the session ends.

---

## Layer 2: Agent Memory (MEMORY.md + USER.md)

**What it is**: Each Deity's persistent operational knowledge and user understanding, stored in text files in their profile directory.

### MEMORY.md — Operational Knowledge

**Location**:
- H_D: `~/.hermes/memories/MEMORY.md`
- All other Deities: `~/.hermes/profiles/<deity>/memories/MEMORY.md`

**What it contains**:
- How the system works (git conventions, Docker quirks, portal paths)
- Ongoing tasks and priorities
- Project structure knowledge
- Technical decisions and their rationale
- Key contacts and conventions

**Who owns it**: Each Deity owns its own `MEMORY.md`. No other Deity may modify it.

### USER.md — User Modeling

**Location**:
- H_D: `~/.hermes/memories/USER.md`
- All other Deities: `~/.hermes/profiles/<deity>/memories/USER.md`

**What it contains**:
- Communication style preferences
- Visual/design taste
- Workflow preferences
- What the Principal cares about

### When to write to MEMORY.md vs USER.md

| Write to MEMORY.md | Write to USER.md |
|-------------------|-----------------|
| "The portal path is `/project/portal/`." | "The Principal prefers concise responses." |
| "Always commit atomically." | "The Principal hates looping on failed tool calls." |
| "This venture uses React + Supabase." | "The Principal likes high-contrast dark UIs." |
| "Budget caps are tracked in `Roster.md`." | "The Principal communicates casually on Telegram." |

---

## Layer 3: Institutional Memory (The Library of Thoth)

**What it is**: Shared, persistent, git-tracked knowledge that belongs to the entire Pantheon, not any single Deity.

**Location**: `/project/The Library of Thoth/` (mapped from `$PANTHEON_ROOT/The Library of Thoth/` on the host).

**What it contains**:
- System documentation (how things work)
- Protocols (how Deities interact)
- Onboarding materials (how new Deities learn)
- Decision records (why things were decided — see `decisions/INDEX.md`)
- Skill registries (what skills exist and their status)
- Canonical source tracking (which document copies are authoritative)
- **The Wiki** (`The Library of Thoth/wiki/`) — the curated synthesis layer following the Karpathy LLM-Wiki pattern (raw → entities → projects/topics). This is where institutional knowledge compounds over time. See `wiki/README.md`.

**Who owns it**: Thoth has exclusive authoring authority. Other Deities may read freely; write requests go through Thoth.

**Version control**: The Library is part of the Pantheon git repository. Changes are tracked, reversible, and auditable.

**Discovery**: All Library documents are indexed by QMD and discoverable via search. See `systems/qmd-knowledge-system.md`.

---

## Layer 3b: Honcho (Cross-Session User Modeling)

**What it is**: A cloud-based service (Plastic Labs) that builds persistent understanding of the Principal across sessions.

**How it works**:
- Automatically injects relevant user context into the system prompt
- Provides a `honcho_context` tool for active querying
- Supports "dialectic" mode (LLM-to-LLM consultation) for deeper reasoning

**Per-Deity config**: Each Deity has its own `honcho.json` with a unique workspace name. Knowledge-focused Deities typically run at `dialecticReasoningLevel: medium`; action-focused Deities run at `low`. See `honcho-setup.md` at the Pantheon root for full configuration.

**What Honcho is NOT**:
- It is not a replacement for `MEMORY.md` (which stores system knowledge).
- It is not a replacement for the Library (which stores institutional knowledge).
- It is supplementary — it makes every response subtly better by remembering the Principal's preferences.

---

## Memory Promotion Rules

Not everything belongs in the Library. Here is what goes where:

| Stay in MEMORY.md | Promote to The Library of Thoth |
|-------------------|------------------------------|
| Deity-specific operational notes | System-wide documentation |
| Temporary task context | Protocols and standards |
| "Today I learned" items | Decision records with rationale |
| Communication style notes | Onboarding materials |
| Per-session observations | Knowledge that outlives any single Deity |
| Quirks of a specific tool | How-to guides for recurring workflows |

**Promotion criteria** (all three must be true):
1. **Durability**: Will this matter in a month?
2. **Multi-agent relevance**: Do other Deities need this?
3. **Reference value**: Will someone search for this?

If yes to all three, it belongs in the Library.

---

## Memory Decay

| Type | Decay Policy |
|------|-------------|
| Session memory | Lost on session reset (per deployment policy) |
| MEMORY.md | Manually maintained; prune stale items periodically |
| USER.md | Manually maintained; evolves with Principal interaction |
| Honcho context | Automatically managed; fades if not reinforced |
| The Library of Thoth | Never decays; updated when reality changes |
| QMD index | Rebuilt on `qmd update && qmd embed`; never decays |

---

## The Six Concrete Tiers

The three architectural layers above contain **six concrete memory tiers**, each with a distinct lifecycle and write authority. The README enumerates these as a flat list:

| # | Tier | Architectural Layer | Owner |
|---|------|---------------------|-------|
| 1 | Session memory | Layer 1 | Hermes (auto) |
| 2 | `MEMORY.md` (operational knowledge) | Layer 2 | Each Deity |
| 3 | `USER.md` (Principal modeling) | Layer 2 | Each Deity |
| 4 | QMD index (hybrid search across all memory + docs) | Cross-cutting | Thoth |
| 5 | The Wiki (curated synthesis) | Layer 3 | Thoth (write); all (read) |
| 6 | Per-Deity custom memory systems (domain-specific structures inside each Realm) | Per-Realm | Each Deity |

Three layers tells you *how* memory is structured. Six tiers tells you *what concretely lives in your filesystem*. Both views are valid; they describe the same architecture.

---

## QMD's Role in Memory

QMD is not a memory store — it is an **index** into existing documents. It makes all of the above discoverable:

- `pantheon-docs` indexes everything in `$PANTHEON_ROOT`
- `hd-memories` indexes H_D's `MEMORY.md` and `USER.md`
- `<deity>-memories` indexes each named Deity's `MEMORY.md` and `USER.md`

Thoth has read access to all agent memory collections, making it the cross-agent knowledge integrator.

For full QMD documentation, see `systems/qmd-knowledge-system.md`.

---

*Maintained by Thoth.*
