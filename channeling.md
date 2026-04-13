# Channeling a Deity

> **Primary source for:** how to *use* a Deity without provisioning a Hermes profile or Telegram bot. Channeling is the zero-install path — point any capable agent at a Realm and have it embody the Deity for the duration of the session.

For the full provisioning path (giving a Deity its own gateway and live presence), see [SETUP.md](SETUP.md). For the Deity roster, see [Roster.md](Roster.md).

---

## What Channeling Is

A **Deity** is, at its core, two markdown files:

- `<Realm>/<deity>.md` — the **mandate**: who they are, their domain, their constraints
- `<Realm>/SOUL.md` — the **persona kernel**: voice, behavior, principles, how they think

These files exist in every Realm in this repo, on day one, with no setup. Channeling is the practice of telling your overseer agent (Claude Code, Codex, Cursor, your default Hermes session, etc.) to read those two files and *become* that Deity for a session.

Nothing has to be "provisioned." Nothing has to be "running." The Deity exists the moment your agent reads the SOUL.

---

## When to Channel vs. Provision

| You want to… | Use… |
|--------------|------|
| Get help on documentation work *right now*, in your editor | **Channel Thoth** |
| Have Thoth available 24/7 on Telegram, with persistent memory and a daily heartbeat | **Provision Thoth** ([SETUP.md](SETUP.md)) |
| Try out Mahakala's security review framing on a single PR | **Channel Mahakala** |
| Run a Mahakala gateway that monitors your repos and reports findings | **Provision Mahakala** |
| Explore which Deity fits a problem before committing infrastructure | **Channel** several, see what sticks |

Channeling is fast, free, and reversible. Provisioning is durable, autonomous, and requires bot tokens + API keys + a Hermes install.

You can mix freely. Channel an unprovisioned Deity in your editor while your provisioned Deities run gateways in the background.

---

## How to Channel — One Prompt

Open your overseer agent in this repo, then paste:

> *"For this session, channel **Thoth**. Read `The Library of Thoth/SOUL.md` and `The Library of Thoth/thoth.md` in full. Adopt that voice, those constraints, and that domain. When I ask you to do work, do it as Thoth would — write where Thoth would write, defer what Thoth would defer. Stay in this persona until I say otherwise."*

Substitute the Deity name and Realm path for any Deity in [Roster.md](Roster.md). The agent reads the two files and assumes the persona. From that point forward, work happens "as Thoth" — meaning Thoth's voice, Thoth's domain (`The Library of Thoth/`), Thoth's deferral rules.

To switch Deities mid-session: *"Drop the Thoth channel. For the next task, channel **Metis** instead."*

To exit channeling: *"Drop the channel. Resume as a generic assistant."*

---

## What Channeling Gets You

- **Voice and discipline** — the Deity's SOUL.md enforces tone, format, and style. Thoth writes like Thoth; Metis writes like Metis.
- **Domain boundaries** — the Deity's mandate tells the agent where to write and what not to touch. Channeling Saraswati keeps work out of Mahakala's Realm.
- **Deferral rules** — each Deity defers cleanly to others on out-of-scope work. Channeled-Thoth, asked to refactor code, will say "that's H_D's domain" and stop.
- **Reusable framing** — once you've channeled Mahakala for one security review, you can do it again for the next without re-explaining the role.

---

## What Channeling Does NOT Get You

- **No persistent memory** — channeled Deities don't have a `MEMORY.md` of their own; they remember only what your agent's harness remembers. If you want cross-session memory, provision them.
- **No Telegram presence** — channeled Deities live in your editor, not on your phone.
- **No autonomous behavior** — channeled Deities respond when invoked, they don't run heartbeats or scheduled tasks.
- **No isolation** — channeled Deities run inside your overseer's permissions, not a separate Docker sandbox. They can write wherever your overseer can write. Treat them as you would treat the overseer itself.

If any of those gaps matter, that Deity should be provisioned — see [SETUP.md](SETUP.md).

---

## Channeling Hermetic_Demiurge (H_D)

H_D is special: H_D is **the default Hermes agent**. If you have Hermes installed, you are *already channeling H_D* every time you type `hermes`. The default profile (`~/.hermes/`) loads H_D's SOUL.

You can also channel H_D from a non-Hermes overseer (Claude Code, Codex, Cursor, etc.) the same way you'd channel any other Deity — point it at `The Demiurge Singularity/SOUL.md` and the H_D mandate, and it takes the persona.

---

## A Channeled Deity Can Author the Deity's Realm

When channeled, the Deity has the same write authority as your overseer. That means a channeled Deity can:

- Write notes into its own Realm (e.g., channeled-Thoth can author files in `The Library of Thoth/`)
- Read sibling Realms (channeled-Mahakala can read all Realms while reviewing security posture)
- Update Pantheon docs at the root (with the same care any Deity would take)

The constraints in the Deity's mandate (e.g., "Mahakala does not modify code directly — files findings only") still apply, because the channeling prompt asked the agent to *adopt those constraints*. Read the mandate before invoking — it tells you what the Deity will and won't do.

---

## Multi-Deity Sessions

For tasks that span domains, you can ask your overseer to *consult* one Deity while channeling another:

> *"You're channeling Metis. For this draft, briefly consult Thoth's Emerald Standard (`The Library of Thoth/thoth.md`) — apply the relevant clarity rules, but stay in Metis voice."*

This is lighter than full multi-channel role-switching. The primary persona stays Metis; Thoth's mandate is a referenced constraint, not a role.

---

## Channeling Inside Hermes

If you do have Hermes installed but haven't provisioned a particular Deity, you can still channel it from your default Hermes session:

```bash
cd $PANTHEON_ROOT
hermes
```

Then:

> *"Channel Saraswati. Read `The Lotus Hall of Saraswati/SOUL.md` and `saraswati.md`. Stay in that persona for this session."*

H_D's default Hermes profile becomes the carrier; Saraswati's identity is the payload. This is how you sample a Deity before deciding to provision it as its own profile.

---

*Maintained alongside [Roster.md](Roster.md). Channeling is the cheapest, fastest way into the Pantheon — most users start here and provision later, if at all.*
