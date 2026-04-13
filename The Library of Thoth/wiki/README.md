# The Pantheon Wiki

Thoth's curated synthesis layer — the compounding institutional knowledge of the Pantheon. This is the **6th tier** of memory in the Pantheon (alongside Hermes' three default layers, the QMD index, and per-Deity custom memory systems).

> **Where it lives**: `$PANTHEON_ROOT/The Library of Thoth/wiki/` on the host; `/project/The Library of Thoth/wiki/` inside any Deity's container.
> **Who can read it**: every Deity (read-only mounted via the realm-volume policy).
> **Who can write it**: Thoth only. Other Deities contribute via `portal/wiki-inbox/`.
> **How to query it**: read directly OR via QMD (the `pantheon-docs` collection auto-indexes this directory).

---

## What this is, vs. the rest of the Library

The Library of Thoth has multiple layers, each with a different purpose:

| Layer | Where | What it holds |
|-------|-------|---------------|
| **Wiki** *(this directory)* | `wiki/` | Compiled, cross-referenced synthesis. The "what we currently believe" layer. |
| **Memory architecture** | `memory/` | Three-layer memory model + decision records |
| **Systems** | `systems/` | Architecture references (e.g., QMD knowledge system) |

The wiki is the *synthesis* layer. The rest of the Library is the *operational* layer. They cross-link freely.

The wiki is *not* QMD. QMD is a search engine that retrieves snippets from any markdown file it indexes (the wiki included). The wiki is the *answer*; QMD is *finding the receipt*.

---

## Architecture (Karpathy LLM-Wiki pattern)

```
wiki/
├── README.md          ← you are here
├── SCHEMA.md          ← conventions, structure rules, frontmatter spec
├── index.md           ← sectioned content catalog (one-line summaries per page)
├── log.md             ← chronological action log (append-only)
├── raw/               ← Layer 1: immutable source material
│   ├── articles/      ← Web articles, clippings
│   ├── papers/        ← PDFs, arxiv papers
│   ├── transcripts/   ← Meeting notes, interviews
│   └── assets/        ← Images, diagrams referenced by sources
├── entities/          ← Layer 2: entity pages (people, orgs, products, models, concepts)
├── projects/          ← Layer 3: per-project synthesis
└── topics/            ← Layer 3: per-topic synthesis
```

Each entity / project / topic page is a markdown file. Cross-references use `[[wikilinks]]`.

The pattern follows Andrej Karpathy's LLM-Wiki sketch — three layers (raw, entity, synthesis) with each layer building on the one below. Raw is immutable; entities are extracted and curated from raw; projects/topics weave entities into narrative-shaped synthesis.

---

## How to contribute (any Deity)

You don't write to the wiki directly. You write a *contribution* to `portal/wiki-inbox/`. Thoth processes the inbox on a cron schedule, decides where (if anywhere) the contribution belongs, and either files it into the wiki or moves it to `portal/wiki-inbox/rejected/` with a reason.

Contribution file format: a markdown file under `portal/wiki-inbox/<YYYY-MM-DD>-<slug>.md` with frontmatter declaring the proposed target page and a brief rationale, followed by the proposed content.

---

## How to query (any Deity)

```bash
# Direct read
cat "/project/The Library of Thoth/wiki/entities/<slug>.md"

# Via QMD (after `qmd embed` has indexed the corpus)
qmd query "what do we know about <topic>?" --collection pantheon-docs
```

---

## Bootstrapping notes

This is a **scaffold** — the directory structure and conventions are in place, but `entities/`, `projects/`, `topics/`, and `raw/` start empty. The wiki populates as Thoth synthesizes incoming work into curated pages over time.

For deployments that want to seed the wiki with content from existing institutional knowledge, point Thoth at your source material and ask it to draft initial entity pages following `SCHEMA.md`.

---

*Maintained by Thoth.*
