# Honcho — Cross-Session User Modeling

> **Primary source for:** Honcho setup, per-Deity honcho.json config, and how Honcho integrates with Hermes. For the roster of which Deities have Honcho enabled, always check against `Roster.md` for current state.

**Status**: Integration guide — set up per your deployment
**Last updated**: 2026-04-13

---

## What Honcho Does

Honcho is an AI-native user modeling service by Plastic Labs. It builds persistent understanding of the user and context across sessions, independent of Hermes' own memory system.

**Key capabilities:**
- **Cross-session memory**: Remembers user preferences, context, and history across separate Hermes sessions
- **Dialectic (peer.chat)**: Queries Honcho for context before responding — LLM-to-LLM consultation for better answers
- **Context injection**: Automatically injects relevant user context into the agent's system prompt
- **`honcho_context` tool**: Agent can actively query Honcho for user insights mid-conversation

This complements Hermes' native memory (`MEMORY.md`) by providing a richer, cross-session user model.

---

## Setup

### Step 1 — Get an API key
Go to https://app.honcho.dev, create an account, and generate an API key.

### Step 2 — Add the key to every active Deity

```bash
# H_D (default profile)
echo "HONCHO_API_KEY=<your-api-key>" >> ~/.hermes/.env

# Every other Deity
echo "HONCHO_API_KEY=<your-api-key>" >> ~/.hermes/profiles/<deity>/.env
```

### Step 3 — Enable in each honcho.json

Edit `~/.hermes/honcho.json` (H_D) and each `~/.hermes/profiles/<deity>/honcho.json` → set `"enabled": true`.

### Step 4 — Restart gateways
```bash
hermes gateway stop && hermes gateway
hermes gateway --profile <deity> &     # repeat for each Deity
```

---

## Config Reference

```json
{
  "enabled": true,
  "workspace": "<agent-name>",
  "aiPeer": "hermes",
  "memoryMode": "hybrid",
  "recallMode": "hybrid",
  "writeFrequency": "async",
  "saveMessages": true,
  "sessionStrategy": "per-repo",
  "dialecticReasoningLevel": "low",
  "dialecticMaxChars": 800
}
```

| Field | Options | Notes |
|-------|---------|-------|
| `memoryMode` | `hybrid`, `context`, `tools` | `hybrid` = auto-inject + tool available |
| `recallMode` | `hybrid`, `context`, `tools` | How retrieval works |
| `sessionStrategy` | `per-repo`, `per-directory`, `per-session`, `global` | Scope of a Honcho session |
| `writeFrequency` | `async`, `turn`, `session`, N (int) | When to write to Honcho |
| `dialecticReasoningLevel` | `minimal`, `low`, `medium`, `high`, `max` | Depth of LLM-to-LLM consultation |

---

## Per-Deity Workspace Isolation

Each Deity should use a unique `workspace` name. This ensures fully isolated user models — H_D and other Deities have separate understanding of the Principal.

| Deity | Workspace | Config Path |
|-------|-----------|-------------|
| Hermetic_Demiurge | `hermetic-demiurge` | `~/.hermes/honcho.json` |
| <deity-name> | `<deity-name>` | `~/.hermes/profiles/<deity>/honcho.json` |

Adjust `dialecticReasoningLevel` per Deity role — knowledge-focused Deities benefit from `"medium"` while action-focused Deities can stay at `"low"`.

---

## Architecture Note

Config resolution order for each agent:
1. `$HERMES_HOME/honcho.json` ← **This is the recommended approach** (per-instance isolation)
2. `~/.honcho/config.json` (global fallback)
3. `HONCHO_API_KEY` env var

Using per-instance `honcho.json` ensures each Deity has a fully isolated workspace and user model.
