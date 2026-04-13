# Realms

Every Deity in the Pantheon has a **Realm** — their sovereign workspace at the project root. Realms ship with the repo. They contain the documents that define each Deity (mandate + SOUL persona) and any domain-specific files the Deity authors over time.

H_D has full read-write access to every Realm. All other Deities have read-write to their own Realm and read-only access to sibling Realms when [provisioned](SETUP.md). When [channeled](channeling.md), a Deity inherits whatever permissions the overseer agent has — the realm-as-sanctum convention is honored at the persona level (the channeled Deity declines to write outside its mandate), not at the filesystem level.

## Directory Structure

```
$PANTHEON_ROOT/
├── The Demiurge Singularity/             ← Hermetic_Demiurge — Builder
├── The Golden Pavilion of Dzambhala/     ← Dzambhala — Strategist
├── The Library of Thoth/                 ← Thoth — Knowledge Engineer
├── The Inner Circle of Metis/            ← Metis — Executive Comms
├── The Vajra Fortress of Mahakala/       ← Mahakala — Security
├── The Forge of Hephaestus/              ← Hephaestus — Craft
├── The Spark of Prometheus/              ← Prometheus — Venture Acceleration
├── The Lotus Hall of Saraswati/          ← Saraswati — Education
├── The Mirror of the Muse/               ← Muse — Creative Direction
└── The Office of Tenjin/                 ← Tenjin — Office Operations
```

New Realms are added when Deities are added. Each Realm follows the naming convention: *The `<Setting>` of `<Deity>`* (or possessive form). The canonical Realm-to-Deity mapping is maintained in [`Roster.md`](Roster.md).

## Realm Contents

Every Realm ships with at minimum:

- **`<deity>.md`** — the Deity's founding mandate (who they are, what they own, what they defer)
- **`SOUL.md`** — the persona kernel (voice, behavior, principles)

These two files are sufficient to **channel** the Deity in any capable agent ([`channeling.md`](channeling.md)). When the Deity is **provisioned** as a Hermes profile ([`SETUP.md`](SETUP.md)), the same `SOUL.md` becomes the agent's persona at gateway start, and the Deity may also accumulate domain-specific files in its Realm over time.

## Key Documents at the Root

| Document | Purpose |
|----------|---------|
| [`monad.md`](monad.md) | Supreme ground truth (one sentence) |
| [`pantheon.md`](pantheon.md) | What Pantheon OS is — canonical definition |
| [`Roster.md`](Roster.md) | Deity catalog — archetype, role, realm, capabilities |
| [`AGENTS.md`](AGENTS.md) | Operating rules every Deity follows |
| [`OVERSEER.md`](OVERSEER.md) | Controller-side rules and key paths |
| [`channeling.md`](channeling.md) | How to use a Deity without provisioning |
| [`SETUP.md`](SETUP.md) | Full provisioning track (Hermes profiles + Telegram) |
| [`model-policy.md`](model-policy.md) | Model registry and selection policy |

---

*Realm names always include the ruling Deity's name, making ownership unambiguous.*
*Governed by the Pantheon OS Constitution. All Deities report to the Principal.*
