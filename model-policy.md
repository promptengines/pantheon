# Model Policy

> **Single source of truth for:** model selection priority, the active default stack, the eligible model roster, and the change log. Per-Deity live state is on the dashboard, not in this file.

**Status**: ACTIVE
**Applies to**: All Hermes agents, CLI instances, and Gateway processes in this Pantheon.

---

## 1. Selection Priority

Models change frequently. Selection priority is fixed:

| Priority | Tier | Description |
|----------|------|-------------|
| 1 | **Subscription** | Models reachable via an existing paid subscription (zero marginal token cost). |
| 2 | **Free (OpenRouter)** | OpenRouter free-tier models — `:free` suffix. |
| 3 | **Price/Performance** | Top models by capability-per-dollar on OpenRouter or direct providers. |

**Default**: All Deities use the same base model unless a per-Deity override is set. Compression and delegation slots may differ from the base — typically a subscription model so auxiliary work is free.

**Authority**: Principal approval is required to change the Tier 1 default or to override the priority order.

---

## 2. Active Models

Set these per your subscription/provider. The dashboard shows the currently-resolved value per Deity in real time.

### Default (Base Model)

| Slot | Model | Provider | Tier | Notes |
|------|-------|----------|------|-------|
| All Deities | `<your-default-model>` | `<your-default-provider>` | `<tier>` | Set per your subscription/provider |

### Auxiliary / Fixed-Purpose Models

| Purpose | Model ID | Provider | Notes |
|---------|----------|----------|-------|
| Compression / summarization | `<your-compression-model>` | `<your-provider>` | Choose a subscription model for zero marginal cost |
| Delegation (sub-agents) | `<your-delegation-model>` | `<your-provider>` | Choose a subscription model for zero marginal cost |
| Voice transcription (Whisper) | `whisper-1` | OpenAI direct | Via `VOICE_TOOLS_OPENAI_KEY` |
| Text-to-speech | `gpt-4o-mini-tts` | OpenAI direct | Via `VOICE_TOOLS_OPENAI_KEY` |

`VOICE_TOOLS_OPENAI_KEY` is always separate and unaffected by base-model changes.

---

## 3. Model Roster (Reference)

Candidate models, organized by tier. Examples only — availability and pricing change frequently. Always check the provider's current offerings.

### Tier 1 — Subscription

Subscription providers commonly used in this Pantheon:

| Provider | Base URL | Key Env Var | Notes |
|----------|----------|-------------|-------|
| opencode-go | `https://opencode.ai/zen/go/v1` | `OPENCODE_GO_API_KEY` | Subscription includes multiple models |
| OpenAI Codex | OpenAI API | OAuth (no API key) | Codex/Codex SDK models |
| Nous Portal | `https://inference-api.nousresearch.com/v1` | OAuth (no API key) | Subscription via portal.nousresearch.com |
| OpenRouter | `https://openrouter.ai/api/v1` | `OPENROUTER_API_KEY` | Aggregates many providers; both free and paid tiers |

Example subscription models (opencode-go):

> **Endpoint compatibility**: Some models use OpenAI-compatible `/chat/completions`; others may use Anthropic-compatible `/messages`. Check provider docs.

| Model | Model ID | Notes |
|-------|----------|-------|
| GLM-5.1 | `glm-5.1` | Strong general purpose |
| Kimi K2.5 | `kimi-k2.5` | Strong code + long context |
| GLM-5 | `glm-5` | Previous generation |
| MiMo-V2-Pro | `mimo-v2-pro` | Reasoning-focused |
| MiMo-V2-Omni | `mimo-v2-omni` | Multimodal |
| MiniMax M2.7 | `minimax-m2.7` | Cost-effective general purpose |
| MiniMax M2.5 | `minimax-m2.5` | Lighter MiniMax variant |

### Tier 2 — Free (OpenRouter)

| Model | OpenRouter ID | Notes |
|-------|---------------|-------|
| Qwen 3.6 Plus | `qwen/qwen3.6-plus:free` | Good free option |
| Qwen 3 235B A22B | `qwen/qwen3-235b-a22b:free` | Larger MoE variant |
| DeepSeek R2 | `deepseek/deepseek-r2:free` | Strong reasoning |
| Gemini 3 Flash | `google/gemini-3-flash-preview:free` | Fast, large context (1M) |

### Tier 3 — Price/Performance (OpenRouter, paid)

| Model | OpenRouter ID | Notes |
|-------|---------------|-------|
| Kimi K2.5 | `moonshotai/kimi-k2.5` | Strong code + long context |
| MiniMax Text 2.7 | `minimax/minimax-text-2.7` | Cost-effective general purpose |
| GLM 5.1 | `zhipuai/glm-5.1` | Strong Chinese + multilingual |
| DeepSeek V4 | `deepseek/deepseek-v4` | Top price/performance for coding |
| Claude Sonnet 4.6 | `anthropic/claude-sonnet-4.6` | High-end paid baseline |

---

## 4. Enforcement

- The Controller verifies model and provider settings on every session start against the **Active Models** table above.
- Any change to the default base model or provider requires Principal approval and a row in the **Change Log** below with date and authorization.
- Compression and delegation slots are managed separately and may legitimately differ from the base.
- The dashboard surfaces drift (deities running off-policy) — fix at the source rather than overriding silently.

---

## 5. Changing the Default Model

1. Update `~/.hermes/config.yaml` → `model.default` + `provider.name` + `provider.base_url`.
2. Update `~/.hermes/profiles/<deity>/config.yaml` → same fields for each Deity.
3. Add the provider's API key to the relevant `.env` files if switching providers.
4. Update the **Active Models** table above with the new model, provider, tier, and date.
5. Restart all gateways (the dashboard "Restart all" button does this).

The dashboard's per-Deity model picker handles steps 1–3 for you and triggers step 5 automatically.

---

## 6. Change Log

Record every default-model change with date and authorization.

| Date | Change | Authorized by |
|------|--------|---------------|
| — | Initial setup: configure per your subscription | Principal |
