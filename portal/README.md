# Portal

The portal is the Pantheon's file-based communication channel — between Deities, between the Controller and Deities, and between any Deity and the Principal. Anything written here is plain markdown, immediately visible on the host filesystem at `$PANTHEON_ROOT/portal/` and accessible from inside every Deity's Docker container at `/project/portal/`.

> **Persistence**: Files in the portal persist until deleted. They are git-trackable when you want institutional memory; ignorable when you don't (see `.gitignore` — by default the portal contents are gitignored, only structural READMEs are tracked).

> **Read authority**: every Deity, plus the Principal (who reads from the host filesystem at any time, no Telegram or CLI required).
> **Write authority**: every Deity within their own filenames; the Controller for `controller-dispatch-*.md` files.

---

## Why the Portal Exists

The portal solves three problems at once:

1. **Inter-Deity coordination** — when one Deity needs another to do something, the request lives here. Telegram messages get buried; portal files persist.
2. **Controller dispatch** — when the host-level overseer wants a Deity to do something specific, it writes a dispatch file. The Deity finds it on its next session.
3. **Principal-facing surfaces** — when a Deity wants the Principal to see something durable (a report, a proposal, a flagged anomaly), it writes here. The Principal can read it from their editor at any time.

The portal is also useful for **the wiki contribution flow**: any Deity that wants to contribute to The Library of Thoth's wiki writes a contribution file to `portal/wiki-inbox/`, and Thoth processes the inbox on a curation cron.

---

## File-Naming Conventions

| Purpose | Filename Pattern |
|---------|-------------------|
| Controller → Deity dispatch | `controller-dispatch-NNN.md` |
| Deity report (general) | `<deity>-report-NNN.md` |
| Cross-Deity handoff | `<sender>-to-<receiver>-NNN.md` |
| System failure flag | `<deity>-system-failure-YYYYMMDD.md` |
| Wiki contribution | `wiki-inbox/<YYYY-MM-DD>-<slug>.md` |

`NNN` is a zero-padded incrementing counter. Use whatever scheme keeps files in chronological order in `ls`.

---

## Subdirectory Conventions

```
portal/
├── README.md                  ← you are here
├── wiki-inbox/                ← Wiki contribution submissions (see The Library of Thoth/wiki/)
│   └── README.md
├── reports/                   ← Periodic reports from Deities
├── principal/                 ← Items the Principal must execute on the host (commands, signoffs)
└── (top-level dispatches and handoffs)
```

Subdirectories are created as needed. The structure is flat by default — only create a subdirectory when there are enough files of that kind to make a flat listing noisy.

---

## How a Deity Uses the Portal

**Writing**:
```bash
# Dispatch from H_D to Thoth
cat > /project/portal/h_d-to-thoth-001.md <<EOF
# Task: Catalog the new model-policy entries

<context, deliverable, deadline>
EOF
```

**Reading at session start**: every Deity scans the portal on boot for dispatches addressed to it (controller-dispatch or `<other-deity>-to-<self>-*.md`). The Deity processes pending dispatches before starting interactive work. See `AGENTS.md` for the boot protocol.

**Closing a dispatch**: rename it from `controller-dispatch-001.md` to `controller-dispatch-001.done.md` and append an "Outcome:" section at the end. The dispatcher (or the Principal) can confirm completion by inspecting the file.

---

## What the Portal Is Not

- **Not a chat log** — for ephemeral chat use Telegram, not the portal. The portal is for things worth persisting.
- **Not a database** — for structured per-Deity state (ledgers, vendor lists, etc.) use that Deity's Realm. The portal is for cross-cutting communication.
- **Not the Library** — the Library is institutional knowledge curated by Thoth. The portal is operational traffic. A portal item that turns out to matter long-term should be promoted into the Library (Thoth handles this on the curation pass).

---

## What's Tracked vs. Ignored in Git

By default, `.gitignore` excludes everything under `portal/` *except* the README files (this one and `wiki-inbox/README.md`). That keeps personal dispatches out of public commits while still shipping the structural conventions. Override per your deployment if you want the portal contents tracked.

---

*The portal is the Pantheon's public square. Use it.*
