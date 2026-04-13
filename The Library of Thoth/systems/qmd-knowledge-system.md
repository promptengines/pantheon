# QMD — Pantheon Knowledge System

How QMD works, what it indexes, and how agents should use it.

**Owner**: Thoth — Thoth manages the QMD index system, ensures it stays current, and monitors its health.

*Last updated: 2026-04-13*

---

## What QMD Is

QMD is a local hybrid search engine that indexes all Pantheon documentation and agent memory. It runs entirely on-device — no API calls, no latency, no data leaving the machine.

QMD combines three search methods into one result:
- **BM25 keyword search** — finds exact terms, names, identifiers
- **Vector similarity** — finds semantically related content even with different wording
- **LLM reranking** — re-orders results by relevance to the actual question

See [qmd-setup.md](../../qmd-setup.md) for installation and collection setup instructions.

---

## Collections

| Collection | Contents | When to Query |
|------------|----------|---------------|
| `<your-pantheon-docs-collection>` (example: `pantheon-docs`) | All markdown files in `$PANTHEON_ROOT` — Roster, AGENTS, models, deity-setup, honcho-setup, skills, ventures, strategies | Any question about how the Pantheon works, who does what, policy, ventures, skills |
| `<deity>-memories` | Per-Deity persistent cross-session memory (`~/.hermes/profiles/<deity>/memories/`) | "What does this Deity know about the user's preferences or past work?" |
| `hd-memories` | H_D's persistent cross-session memory (`~/.hermes/memories/`) | "What does H_D know about the user's preferences or past work?" |

The `<your-pantheon-docs-collection>` collection (e.g., `pantheon-docs`) is the primary corpus. It includes strategy documents, operating guides, skills, agent configs, and everything in the portal directory.

---

## Thoth's Special Access

Thoth has **read access to all agent memory collections**:
- `thoth-memories` (own, read-write)
- `hd-memories` (read-only)
- Other Deity memory collections (read-only)

This makes Thoth uniquely positioned to synthesize knowledge across the entire Pantheon. Other agents only access their own memory collections.

---

## When to Use QMD

**Use QMD before answering questions about:**
- How the Pantheon system works
- What model or provider to use
- What a specific Deity's role or capabilities are
- What ventures exist and their status
- What the current policy is on anything
- How to do any Pantheon-specific task
- Any constitutional or governance question

**Use QMD before making decisions about:**
- Whether a proposed change aligns with existing patterns
- What precedent exists for a new approach
- What other agents are currently working on
- Whether a tool or integration already exists

**The rule**: If you're about to answer from memory and the answer might be in the Pantheon docs — search first. Your training data doesn't know this system. The docs do.

**Do NOT use QMD for:**
- General coding questions, library syntax, algorithms — use your weights or web search
- Tasks that don't require Pantheon-specific knowledge
- Real-time data (stock prices, current events) — QMD is not a web search

---

## How to Use QMD via MCP

The `mcp__qmd__query` tool is the primary interface. Call it with an array of search objects.

### Single natural language query

```json
{
  "searches": [
    { "type": "vec", "query": "what is the model policy for Hermes agents" }
  ],
  "collections": ["pantheon-docs"]
}
```

### Combined keyword + semantic (better recall)

```json
{
  "searches": [
    { "type": "lex", "query": "model policy openrouter" },
    { "type": "vec", "query": "which model should Hermes agents use by default" }
  ],
  "collections": ["pantheon-docs"]
}
```

### Hypothetical answer (best for complex topics)

```json
{
  "searches": [
    { "type": "lex", "query": "deity creation setup profile" },
    { "type": "vec", "query": "how to create a new Deity in the Pantheon" },
    { "type": "hyde", "query": "To create a new Deity, you clone a Hermes profile, write a SOUL.md, configure the .env with a Telegram bot token, enable Honcho, and register the Deity in Roster.md" }
  ],
  "collections": ["pantheon-docs"],
  "limit": 8
}
```

### Searching agent memories

```json
{
  "searches": [
    { "type": "vec", "query": "user's preferences for code style" }
  ],
  "collections": ["hd-memories"]
}
```

### Omit collections to search everything

```json
{
  "searches": [
    { "type": "vec", "query": "Prometheus venture ignition" }
  ]
}
```

---

## Other MCP Tools

| Tool | Use Case |
|------|----------|
| `mcp__qmd__query` | Primary search — hybrid lex/vec/hyde |
| `mcp__qmd__get` | Retrieve a specific document by path |
| `mcp__qmd__multi_get` | Retrieve multiple documents by glob or comma-separated paths |
| `mcp__qmd__status` | Check index health, collection sizes, last update time |

---

## Keeping the Index Fresh

The index is updated manually. After significant doc changes, run:

```bash
cd $PANTHEON_ROOT && qmd embed
```

Or use the reindex script:

```bash
bash $PANTHEON_ROOT/Library\ of\ Thoth/systems/reindex-qmd.sh
```

**Thoth is responsible for triggering re-indexes.** This includes:
- After a new Deity is provisioned
- After significant documentation additions or changes
- As part of the weekly operating review
- After any major decision or strategy document is added

**Recommended reindex schedule**:
| Trigger | Action |
|---------|--------|
| New Deity provisioned | Reindex immediately |
| Major doc addition | Reindex within 24 hours |
| Weekly review | Reindex as part of review |
| New venture created | Reindex immediately |
| Agent reports missing results | Check status + reindex if needed |

---

## Thoth's QMD Management Duties

As QMD manager, Thoth is responsible for:

1. **Index health monitoring** — Check `qmd status` regularly. Verify collections are current and embeddings are fresh.
2. **Reindexing** — Trigger reindex after significant doc changes (use `reindex-qmd.sh`).
3. **Coverage auditing** — Periodically verify that new Library documents are indexed and searchable.
4. **Collection hygiene** — Ensure agent memory collections stay synchronized with actual memory files.
5. **Performance tuning** — Monitor query performance and adjust search parameters if needed.
6. **Documentation** — Maintain this document and update it when QMD changes.

**QMD management commands**:
```bash
# Check index status and health
qmd status

# Update indexes (scan for new/changed files)
qmd update

# Rebuild embeddings (incremental)
cd $PANTHEON_ROOT && qmd embed

# Full reindex (update + force embed)
bash $PANTHEON_ROOT/Library\ of\ Thoth/systems/reindex-qmd.sh --force
```

## Collection Paths by Agent

| Agent | Own Collection | Read Access | Manager |
|-------|----------------|-------------|---------|
| H_D | `hd-memories` | `pantheon-docs`, `hd-memories` | H_D |
| <deity> | `<deity>-memories` | `pantheon-docs`, `<deity>-memories` | <deity> |
| Thoth | `thoth-memories` | `pantheon-docs`, all Deity memory collections | **Thoth** |
| Controller | N/A (not a Hermes agent) | `pantheon-docs` | — |
| **QMD Index** | All collections | — | **Thoth** |

---

*Source: qmd-setup.md, Thoth mandate*
