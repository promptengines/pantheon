# Shared Skills

Reusable procedures, recipes, and workflow templates that any Deity can invoke. Skills compound: when one Deity discovers a better way to do something, it promotes the procedure into this directory and the next Deity benefits.

## Layout

```
skills/
├── README.md                  ← you are here
└── <skill-name>/
    └── SKILL.md               ← the skill itself
```

Each skill is a directory with a `SKILL.md` at its root. Larger skills can include sub-files (templates, examples, reference data) but `SKILL.md` is always the entry point.

## Skill Format

Every `SKILL.md` starts with YAML frontmatter:

```yaml
---
name: <kebab-case-skill-name>
description: <one sentence — what this skill does>
version: 1.0.0
triggers:
  - "phrase that should invoke this skill"
  - "another phrase"
---
```

Body sections (in order):

```markdown
# <Skill Title>

## Purpose
Why this skill exists. What problem it solves.

## When
When to invoke (e.g., "daily at 03:00 CT", "after every PR merge", "when the Principal asks for X").

## How
Step-by-step procedure. Be concrete. Include exact commands, file paths, and templates.

## Discipline
Rules to follow when running this skill — what *not* to do, common pitfalls, escalation triggers.
```

## Recursive Self-Improvement

Skills are versioned (`version` in frontmatter). When a Deity finds an improvement to an existing skill, it bumps the version and notes the change at the bottom of `SKILL.md`:

```markdown
## Changelog
- 1.1.0 (YYYY-MM-DD, by <Deity>): <what changed and why>
```

The Principal periodically reviews changes. Skills that prove load-bearing get hardened; skills that drift toward complexity without value get pruned.

## How a Deity Invokes a Skill

1. **Read the skill** before executing it. Skills are not silent — they declare their preconditions.
2. **Honor the discipline rules** even if they feel pedantic. They exist because someone failed at this before.
3. **Document the invocation** if the skill produces an artifact (a report, a dispatch, a commit) — the artifact should reference the skill by name.

## Adding a New Skill

1. Create `skills/<skill-name>/SKILL.md` with the format above.
2. Pick triggers that are unambiguous — phrases that *only* mean this skill, not generic words.
3. Test it: invoke the skill in a session and verify the steps work end-to-end.
4. Commit it.

## Channeling and Skills

When a Deity is **channeled** (no Hermes profile), the channeling agent should still read relevant skills. The directive is: "Before doing X, check `skills/` for a relevant procedure and follow it."

---

*Skills are the compounding layer of Pantheon expertise. Treat them as institutional memory of "how we do this."*
