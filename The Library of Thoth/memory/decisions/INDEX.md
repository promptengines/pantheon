# Decision Log — Index

Master list of significant decisions made in the Pantheon, with rationale and review dates.

---

## Active Decisions

_No decision records yet — populate as your Pantheon evolves._

---

## How to Use This Log

1. When a meaningful decision is made, create a record at `The Library of Thoth/memory/decisions/DR-YYYY-NNN.md` using the template below.
2. Add a one-line entry to the Active Decisions table above (Date, ID, Title, Owner, Status, Review).
3. Set a review date (default: 6 months out).
4. When the review date arrives, revisit the decision and update its `Status`.

A decision is worth recording when:
- It changes how the Pantheon is structured, deployed, or operated.
- It locks in a tradeoff that future-you will want to understand.
- It would otherwise be reconstructed from chat history or commit messages.

Routine task choices, ephemeral fixes, and code-level patterns do not need records — those belong in `MEMORY.md` or commit messages.

---

## Decision Record Template

```markdown
# Decision Record — [Short Title]

**ID**: DR-YYYY-NNN
**Date**: YYYY-MM-DD
**Decision Maker**: [Principal / Deity name]
**Review Date**: YYYY-MM-DD
**Status**: ACTIVE  <!-- ACTIVE | SUPERSEDED | DEPRECATED -->

---

## Context

[What was the situation? What forced a decision?]

## Options Considered

1. **[Option 1]** — short description, key tradeoff.
2. **[Option 2]** — short description, key tradeoff.
3. **[Option 3]** — short description, key tradeoff.

## Decision

[What was chosen.]

## Rationale

[Why this option over the others. Reference any constraints, costs, or principles invoked.]

## Consequences

[Expected outcomes — capability gained, capability foregone, follow-up work created.]

---

*Captured by: [Deity name]*
```

---

*Maintained by Thoth.*
