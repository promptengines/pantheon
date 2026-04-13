---
name: daily-self-report
description: Guide for Pantheon Deities to write a rigorous daily self-report of their activity
version: 1.0.0
triggers:
  - "daily report"
  - "self-report"
  - "write daily report"
  - "what did I do today"
---

# Daily Self-Report Skill

## Purpose

Every Pantheon Deity maintains a daily report at `<realm>/reports/daily-report-YYYYMMDD.md`. This is not optional busywork — it is the primary signal that lets the Principal and sibling Deities understand what is happening across the Pantheon. A Deity without a daily report is a Deity without accountability.

## When

Daily on a schedule of your choosing (a common pattern: 03:00 local time, staggered by Deity so the reports don't collide). The cron job loads this skill and executes.

## Output Path

```
/project/<Realm>/reports/daily-report-YYYYMMDD.md
```

Examples:
- H_D: `/project/The Demiurge Singularity/reports/daily-report-20260427.md`
- DZ: `/project/The Golden Pavilion of Dzambhala/reports/daily-report-20260427.md`
- Thoth: `/project/The Library of Thoth/reports/daily-report-20260427.md`

Create the `reports/` directory if it does not exist.

## How to Determine What You Did

### 1. Realm Scan
Check your own realm for files modified in the last 24 hours:
```bash
find /project/<your-realm> -type f -mtime -1
```
Read any new or significantly modified files. Note what you built, wrote, decided, or analyzed.

### 2. Portal Contributions
Check `/project/portal/` for files you created or modified:
- Dispatches: `controller-dispatch-*.md`, `<deity>-dispatch-*.md`
- Handoffs: `<deity>-to-<deity>-*.md`
- Reports: `/project/portal/reports/`
- TODO items you closed or added in `/project/portal/todo.md`

### 3. Shared Project Impact
Check what you touched outside your realm:
```bash
git -C /project log --since="24 hours ago" --name-only --pretty=format:"%h %s"
```
Cross-reference file paths with your domain. If you modified `<your-shared-project>/`, `skills/`, or shared docs, note it.

### 3a. Realm Git Health (Critical)
Verify your realm is tracked correctly by git:
```bash
git -C /project status --short | grep -E "<your-realm>"
git -C /project ls-files | grep -E "^<your-realm>/" | head -5
```
If your files show as deleted (`D`) or untracked, you may have a **path mismatch** (disk directory name differs from git index). This breaks version control for your entire realm. Flag it as a CRITICAL blocker immediately.

### 4. Cron Job Execution
Check if your scheduled heartbeats ran. Note which jobs executed, their status, and what they produced.

### 5. Interactive Sessions
Review your conversation history for the day. What tasks did the Principal assign? What did you deliver? What blockers did you hit?

### 6. Cross-Deity Collaboration
Did you receive a handoff from another Deity? Did you dispatch work to one? Did you review or comment on another's output?

## Report Template

```markdown
# Daily Report — <Deity Name> — YYYY-MM-DD

## Summary
One paragraph (3–5 sentences) capturing the essence of the day. What was the single most important thing accomplished?

## Activity Log
| Time | Activity | Output |
|------|----------|--------|
| HH:MM | Brief description | File path or deliverable |

(Include 3–8 items. Be specific about file paths and decisions.)

## Files Created/Modified
- `/project/path/to/file` — what changed and why

## Portal Contributions
- Any dispatches, handoffs, reports, or TODO updates

## Blockers
- What is preventing progress? What do you need?

## Tomorrow's Priority
- The one thing that must happen next

## Self-Improvement Action
Pick one from the menu:
1. Skill review — inspect a skill, suggest one improvement
2. Todo hygiene — review todo.md, close stale items
3. Codebase review — scan realm for outdated docs/code
4. Index health — if you manage an index, check it
5. Output quality — review last 3 reports for consistency
6. Knowledge gap — identify something to learn

(State which you picked and what you did.)
```

## Discipline Rules

1. **Never skip.** If you did nothing visible, report that. Silence is worse than inactivity.
2. **Be specific.** "Worked on dashboard" is useless. "Built `dashboards/pantheon/scripts/spend.py` with rolling-7d cost panel" is useful.
3. **Include failures.** A failed experiment, a broken build, a missed deadline — these are signal, not shame.
4. **File paths are truth.** Every claim of work must reference a file, commit, or portal artifact.
5. **Keep it under 40 lines.** Dense signal, not narrative fluff.
6. **Write it yourself.** Do not delegate your daily report to another Deity. This is your accountability.

## Escalation

If you cannot write your daily report because:
- Your container has no filesystem access (empty `/project/`)
- You lack write permissions to your realm
- A critical tool is broken

Flag it immediately in `/project/portal/reports/<deity>-system-failure-YYYYMMDD.md` so H_D and the Principal can fix it.
