# Memory Systems — Pantheon OS

**Maintained by**: Thoth

This document catalogues every memory system active in the Pantheon. Understanding these systems is essential before building anything that needs to persist, retrieve, or reason over accumulated knowledge.

---

## Overview

The Pantheon uses seven distinct memory systems. They operate at different timescales, serve different purposes, and are managed by different agents. No single system is sufficient — they complement each other.

These map to the **six concrete tiers** described in the README and in `memory-architecture.md`: tiers 1–3 are session + the two agent files (`MEMORY.md`, `USER.md`), tier 4 is QMD, tier 5 is the Wiki, tier 6 is per-Deity custom memory. Honcho, Portal, and Controller Memory are supporting systems that wrap these tiers.

| System | Timescale | Purpose | Who Manages |
|--------|-----------|---------|------------|
| **Honcho** | Cross-session, long-term | User modeling — learns the Principal's preferences over time | Per-Deity; Thoth oversees |
| **QMD** | Persistent, searchable | Semantic search over all Pantheon docs and agent memory files | Thoth administrates |
| **Agent Memory Files** | Persistent, per-Deity | Each Deity's own `MEMORY.md` and `USER.md` | Each Deity writes |
| **The Wiki** | Persistent, curated | Karpathy-style synthesis layer in The Library — `raw/` → `entities/` → `projects/topics/` | Thoth writes; all read |
| **Per-Deity Custom Memory** | Persistent, domain-specific | Whatever structures a Deity needs inside its Realm (Thoth's dedup tracking, a strategist's portfolio ledger, etc.) | Each Deity inside its Realm |
| **Portal** | Ephemeral-to-persistent | Inter-agent and Controller communication | Controller manages |
| **Controller Memory** | Cross-session, Controller-only | Controller's own cross-session memory | Auto-managed |

---

## 1. Honcho — Cross-Session User Modeling

**What it is**: An external user-modeling service. Each time a Deity responds to the Principal, it can store observations about the Principal's preferences, communication style, goals, and context. In future sessions, those observations are retrieved and injected into the Deity's context — giving the impression of genuine memory across conversations.

**Where it lives**: External Honcho service (API key in each Deity's `.env`). Local `honcho.json` config in each Hermes profile directory.

**Profile locations**:

| Deity | honcho.json location |
|-------|---------------------|
| H_D (default) | `~/.hermes/honcho.json` |
| Any other | `~/.hermes/profiles/<deity>/honcho.json` |

**`dialecticReasoningLevel`**:
- Action-focused Deities (builder, strategist): `low`
- Knowledge-focused Deities (Thoth-class): `medium` — deeper contextual reasoning for synthesis

**Initialization**: Lazy — initializes on the first conversation that includes Honcho config.

**Use cases**:
- Remembering the Principal's communication preferences
- Tracking ongoing project context across sessions
- Building a model of the Principal's priorities and blindspots over time

See `honcho-setup.md` at the Pantheon root for full config.

---

## 2. QMD — Hybrid Search Engine

**What it is**: QMD is a local-first hybrid search engine combining BM25 keyword search, vector embeddings, and optional LLM reranking. It exposes itself as an MCP server, making it available as a tool to any MCP-compatible agent.

**Collections** (recommended set; adjust per deployment):

| Collection | Path | Contents |
|------------|------|----------|
| `pantheon-docs` | `$PANTHEON_ROOT` | All Pantheon markdown docs |
| `hd-memories` | `~/.hermes/memories` | H_D's memory files |
| `<deity>-memories` | `~/.hermes/profiles/<deity>/memories` | Each named Deity's memory files |

**MCP integration**:
- Registered in `$PANTHEON_ROOT/.mcp.json` for Controller access
- Registered in each Deity `config.yaml` under `mcp_servers.qmd`

**Search commands**:
```bash
# Fast BM25 search (use for real-time UI)
qmd search "query" --collection pantheon-docs

# Semantic search with LLM expansion (slower, better)
qmd query "query" --collection pantheon-docs

# Fetch full document by qmd:// URI
qmd get qmd://pantheon-docs/path/to/file.md
```

**Re-indexing**: Run `cd $PANTHEON_ROOT && qmd embed` after major doc changes. Takes a few minutes depending on corpus size.

**Admin responsibility**: Thoth owns the index — monitors health, triggers reindexes, audits coverage. See `systems/qmd-knowledge-system.md`.

---

## 3. Agent Memory Files — Per-Deity Markdown Notes

**What it is**: Each Deity writes markdown memory files to their designated memories directory. These are plain `.md` files that get indexed by QMD, making them searchable across sessions.

**Locations**:

| Deity | Memory directory |
|-------|----------------|
| H_D (default) | `~/.hermes/memories/` |
| Any other | `~/.hermes/profiles/<deity>/memories/` |

**Required files**:
- `MEMORY.md` — operational knowledge
- `USER.md` — Principal modeling

**Format**: Unstructured markdown. Deities write whatever is worth remembering — decisions, learnings, project state, user preferences, technical findings.

**Retrieval**: Via QMD search. Deities can query their own collection or, with appropriate access, other Deities' collections. Thoth typically has read access to all memory collections for cross-agent synthesis.

**Sovereignty**: Each Deity's memories are theirs. No other Deity writes to another's memory directory without permission.

---

## 4. The Wiki — Curated Synthesis

**What it is**: A Karpathy-style LLM-Wiki living at `The Library of Thoth/wiki/`. Three sub-layers: `raw/` (immutable source material), `entities/` (extracted/curated pages on people, orgs, products, models, concepts), and `projects/` + `topics/` (narrative-shaped synthesis built from entities). Every page follows the schema in `wiki/SCHEMA.md`; cross-references use `[[wikilinks]]`.

**Where it lives**: `$PANTHEON_ROOT/The Library of Thoth/wiki/` on the host; mounted into every Deity's Docker container.

**Write authority**: Thoth only. Other Deities contribute via `portal/wiki-inbox/<YYYY-MM-DD>-<slug>.md` — Thoth processes the inbox on a curation cron, files accepted contributions into the appropriate layer, or rejects with a reason.

**Read authority**: every Deity (read-only realm mount).

**Use cases**:
- "What do we currently believe about X?" — entity page
- "Where did we land on this project's strategy?" — project page
- "What is the canonical reference for this topic?" — topic page

**Why it's separate from MEMORY.md and from QMD**:
- `MEMORY.md` is a Deity's *private notebook* — fragmented, raw, owned by one Deity.
- The Wiki is the Pantheon's *publication layer* — curated, cross-referenced, schema-enforced.
- QMD *finds* whatever exists; the Wiki *commits to a current best understanding*.

---

## 5. Per-Deity Custom Memory

**What it is**: Domain-specific memory structures each Deity builds inside its own Realm to track the kind of state its work requires. There is no single shape — each Deity invents what it needs.

**Examples**:
- **Thoth** — dedup tracking (which markdown files are canonical when a doc has been duplicated), reindexing logs.
- **Dzambhala** — portfolio ledger, position sizes, growth metrics over time.
- **Mahakala** — vulnerability log, secrets-rotation history, dependency-audit trail.
- **Tenjin** — vendor list, contract status table, A/R + A/P ledger, recurring-subscription registry.
- **Prometheus** — outreach pipeline, campaign metrics, GTM experiment log.

**Where it lives**: inside the Deity's Realm (`$PANTHEON_ROOT/<Realm>/`). Each Deity is sovereign over the structure.

**Indexing**: QMD sees these files as part of `pantheon-docs` — they are searchable across the system even though their format is bespoke.

**Why it matters**: not every domain fits `MEMORY.md`. A wealth Deity needs structured ledgers; a security Deity needs a CVE log; a librarian needs canonical-source tables. The Pantheon doesn't force a one-size-fits-all schema.

---

## 6. Portal — Inter-Agent Communication

**What it is**: The portal is the file-based communication channel between Deities and the Controller. Files are written to `$PANTHEON_ROOT/portal/` and read by the intended recipient.

**Conventions**: See `AGENTS.md` → "Inter-Agent Communication" for the file-naming convention and dispatch protocol.

**Persistence**: Portal files persist until deleted. They are indexed by QMD as part of `pantheon-docs`. This means old portal messages are discoverable via search — useful for institutional memory, but worth pruning periodically.

**Use cases**:
- Controller dispatching tasks to Deities
- Deities surfacing decisions that need Principal approval
- Cross-Deity coordination when real-time messaging isn't needed

---

## 7. Controller Memory — Host-Side Cross-Session Memory

**What it is**: The auto-memory system built into the Controller's harness (e.g., Claude Code's auto-memory). Stores user information, feedback, project context, and references across Controller sessions.

**Location**: Harness-managed, typically under the Controller's per-project memory directory.

**Index**: A `MEMORY.md` index file in that directory — loaded into every Controller session as context.

**Types**:
- `user` — Principal's role, preferences, expertise
- `feedback` — Guidance on how the Controller should work
- `project` — Ongoing work, decisions, deadlines
- `reference` — Pointers to external systems and resources

**Managed by**: The Controller. Auto-saved when significant information is shared.

---

## What Is Not Memory

For clarity: these are **not** memory systems — they are identity and knowledge infrastructure:

- **SOUL.md** — Hermes persona kernel. Defines voice and behavior, not accumulated knowledge.
- **`<deity>.md`** — Deity mandate and archetype. Constitutional, not episodic.
- **The Library of Thoth docs** — Reference documentation. Authoritative, not personalized.

---

## Summary — When to Use What

| Need | System |
|------|--------|
| "Remember what the Principal prefers" | Honcho |
| "Find docs about X in the Pantheon" | QMD — `pantheon-docs` |
| "What did this Deity learn last month?" | QMD — `<deity>-memories` |
| "Write something down for my next session" | Agent memory files (`MEMORY.md`) |
| "What's our current best understanding of X?" | The Wiki — entity / topic page |
| "Track structured domain state (portfolio, vendors, CVEs, etc.)" | Per-Deity custom memory inside the Realm |
| "Send a task to another Deity" | Portal |
| "Remember something across Controller sessions" | Controller Memory |

---

*Maintained by Thoth.*
