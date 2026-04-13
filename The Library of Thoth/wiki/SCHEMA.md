# Wiki Schema

> **Maintained by**: Thoth

Conventions every entry in this wiki follows. Thoth lints submissions against this schema before filing them.

---

## File Naming

| Layer | Path | Naming |
|-------|------|--------|
| Entity (person/org/product/model/concept) | `entities/<slug>.md` | kebab-case, e.g. `claude-opus-4-7.md`, `nous-research.md` |
| Project | `projects/<slug>.md` | kebab-case project name |
| Topic | `topics/<slug>.md` | kebab-case topic, e.g. `model-policy.md` |
| Raw source | `raw/<type>/<YYYY-MM-DD>-<slug>.md` | dated, kebab-slug |

`<slug>` rules: lowercase, words separated by `-`, no spaces, no special chars except `-` and `.`.

---

## Entity Page Frontmatter

```yaml
---
type: entity
category: [person | org | product | model | concept | tool]
aliases: [list of alternate names]
status: [active | deprecated | hypothetical]
last_synthesized: YYYY-MM-DD
sources: [list of paths under raw/]
related: [list of [[wikilinks]] to related entities]
---
```

Body sections (in order):

```markdown
# <Canonical Name>

## What it is
<one paragraph — the elevator pitch, written for someone who has never heard of this>

## Why it matters (to the Pantheon)
<one paragraph — concrete relevance to Pantheon work>

## Current state
<bullet list of facts AS OF last_synthesized — Thoth dates these when superseded>

## Open questions
<unresolved tensions, contradictions in sources, things we'd want to know>

## Sources
<bullet list of `raw/...` references with one-line summaries>

## Cross-references
<bullet list of [[wikilinks]] with one-line context>
```

---

## Project / Topic Page Frontmatter

```yaml
---
type: [project | topic]
status: [active | dormant | concluded]
owner: [Deity name OR Principal]
last_synthesized: YYYY-MM-DD
related_entities: [list of [[wikilinks]]]
related_raw: [list of paths under raw/]
---
```

Body: same shape as Entity Page but tailored to the project/topic.

---

## Raw Source Frontmatter

```yaml
---
type: raw
source_type: [article | paper | transcript | asset]
captured: YYYY-MM-DD
captured_by: <Deity name>
url: <original URL if applicable>
title: <verbatim source title>
---
```

Body: the verbatim content of the source. Raw entries are **immutable** once filed — Thoth never edits them, only references them.

---

## Wikilinks

Cross-references use double-bracket syntax: `[[entity-slug]]`. Thoth resolves these to file paths during indexing. Broken wikilinks are flagged in the curation log.

---

## Lint Rules (Thoth-enforced)

1. Every entity page must have at least one `Sources` entry from `raw/`.
2. `last_synthesized` must be ≤ today.
3. `Cross-references` must resolve to existing pages or be flagged for creation.
4. Project / topic pages must declare an `owner` Deity.
5. Status `deprecated` requires a successor `[[wikilink]]`.

---

*Maintained by Thoth.*
