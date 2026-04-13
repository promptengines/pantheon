# QMD — Hybrid Search for the Pantheon

> **Primary source for:** QMD install, collection setup, MCP integration, and re-indexing (Controller-side operations).
> For *how Deities should use QMD* at query time, see the QMD query guide in your Realm or `hermes-how-to.md`.

**Status**: Integration guide — set up per your deployment
**Last updated**: 2026-04-13

---

## What QMD Is

[qmd](https://github.com/tobi/qmd) is a local-first hybrid search engine that combines BM25 keyword search, vector embeddings, and LLM reranking into a single semantic search tool. It exposes itself as an MCP server (`qmd mcp`), making it available as a tool to any MCP-compatible AI agent.

**Why it matters for the Pantheon**: Every Deity can have semantic search over the entire Pantheon knowledge base — project docs, agent memories, skills — without sending data to any external service.

---

## Installation

```bash
npm install -g qmd
# Binary at: ~/.npm-global/bin/qmd
```

**Embedding model** (~328MB, downloaded on first use):
```bash
qmd embed  # triggers model download if not present
```

---

## Collections

Collections are indexed directories. Each collection is a named, searchable corpus.

| Collection | Path | Contents |
|------------|------|----------|
| `pantheon-docs` | `$PANTHEON_ROOT` | All Pantheon OS markdown docs |
| `<deity>-memories` | `~/.hermes/profiles/<deity>/memories` | Per-Deity cross-session memory files |
| `hd-memories` | `~/.hermes/memories` | H_D cross-session memory files |

### Collection Commands

```bash
# List all collections
qmd collection list

# Add a collection (run from the target directory)
cd /path/to/directory && qmd collection add .

# Re-embed after new files added
cd $PANTHEON_ROOT && qmd embed

# Search from CLI
qmd search "model policy" --collection pantheon-docs
```

---

## MCP Integration

qmd runs as an MCP server via stdio:

```bash
~/.npm-global/bin/qmd mcp
```

All agents and your overseer connect to this server.

---

## Overseer / Controller Integration

Register qmd as an MCP server in your overseer's configuration.

**Example** (for Claude Code, `.mcp.json` at project root):

```json
{
  "mcpServers": {
    "qmd": {
      "command": "~/.npm-global/bin/qmd",
      "args": ["mcp"]
    }
  }
}
```

Your overseer can now search the Pantheon knowledge base semantically during any session.

---

## Hermes Deity Integration

Each Deity's `config.yaml` has `mcp_servers.qmd` configured:

```yaml
mcp_servers:
  qmd:
    command: <your-qmd-binary-path>
    args:
    - mcp
```

| Deity | Config Path | Status |
|-------|-------------|--------|
| Hermetic_Demiurge | `~/.hermes/config.yaml` | Configure per your setup |
| <deity-name> | `~/.hermes/profiles/<deity>/config.yaml` | Configure per your setup |

**Note**: `mcp_servers.qmd.command` in `config.yaml` must be a literal absolute path, not a `~/` expansion — Hermes does not expand tildes there. Use the full absolute path for your machine (e.g. `/home/<user>/.npm-global/bin/qmd` or `/Users/<user>/.npm-global/bin/qmd`).

---

## Keeping the Index Fresh

The `pantheon-docs` collection must be re-embedded when significant new files are added:

```bash
cd $PANTHEON_ROOT && qmd embed
```

This is a fast incremental operation after the first run — only new/changed files are processed.

**Recommended**: Run after major documentation updates or when adding a new Deity.

---

## Troubleshooting

**qmd not found**:
```bash
export PATH="$PATH:~/.npm-global/bin"
# Add to ~/.zshrc or ~/.bash_profile for persistence
```

**MCP server not loading in overseer**: Restart the overseer session. MCP servers typically load at session start.

**MCP server not loading in Hermes**: Restart the affected gateway. Config changes take effect on gateway restart.

**Search returns stale results**: Re-run `qmd embed` from the collection directory.
