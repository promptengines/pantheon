#!/bin/bash
# =============================================================================
# Pantheon — Hermes Model Switcher
# =============================================================================
# Switches the default model for one or more Hermes profiles.
# After switching, restarts the affected gateway(s).
#
# Usage:
#   bash scripts/hermes-switch-model.sh <model-id> [--profile <name>|--all]
#
# Examples:
#   bash scripts/hermes-switch-model.sh openai/gpt-5.4-nano
#   bash scripts/hermes-switch-model.sh anthropic/claude-sonnet-4.6 --profile thoth
#   bash scripts/hermes-switch-model.sh google/gemini-2.5-flash --all
#
# The model ID must be a valid model identifier for your configured provider.
# See model-policy.md for available model options and selection policy.
# =============================================================================

set -euo pipefail

HERMES_HOME="${HERMES_HOME:-$HOME/.hermes}"

# ─── Portable sed -i ────────────────────────────────────────────────────────
# macOS requires `sed -i ''` (empty extension argument).
# Linux requires `sed -i` (no extension argument at all).
# This function abstracts the difference so the script works on both.

sed_inplace() {
    local pattern="$1"
    local file="$2"
    if [[ "$(uname)" == "Darwin" ]]; then
        sed -i '' "$pattern" "$file"
    else
        sed -i "$pattern" "$file"
    fi
}

# ─── Read model from config ────────────────────────────────────────────────
# Config may use nested format (model:\n  default: <id>) or flat format
# (model: <id>). This function handles both.

read_model() {
    local config_file="$1"
    if [ ! -f "$config_file" ]; then
        echo ""
        return
    fi
    # Try nested format first: look for indented "default:" under "model:"
    local nested_model
    nested_model=$(awk '/^model:/{found=1; next} found && /^[[:space:]]*default:/{gsub(/^[[:space:]]*default:[[:space:]]*/, ""); print; exit}' "$config_file" 2>/dev/null || true)
    if [ -n "$nested_model" ]; then
        echo "$nested_model"
        return
    fi
    # Fall back to flat format
    grep "^model:" "$config_file" 2>/dev/null | awk '{print $2}' || echo ""
}

# ─── Model Presets ──────────────────────────────────────────────────────────
# Edit this section to add your own model presets. Presets are optional —
# you can also pass a raw model ID directly.
# All models below are examples — availability depends on your provider.

declare -A PRESETS
PRESETS[nano]="openai/gpt-5.4-nano"
PRESETS[gpt54]="openai/gpt-5.4"
PRESETS[gpt54mini]="openai/gpt-5.4-mini"
PRESETS[sonnet]="anthropic/claude-sonnet-4.6"
PRESETS[gemini]="google/gemini-2.5-flash"
PRESETS[qwen]="qwen/qwen3.6-plus"

# ─── Functions ───────────────────────────────────────────────────────────────

switch_profile() {
    local PROFILE_HOME="$1"
    local MODEL="$2"
    local PROFILE_NAME="$3"

    # Determine config file path
    local CONFIG_FILE="$PROFILE_HOME/config.yaml"

    if [ -f "$CONFIG_FILE" ]; then
        # Try nested format first (model:\n  default: <id>)
        if grep -q "^model:" "$CONFIG_FILE" && grep -q "^[[:space:]]*default:" "$CONFIG_FILE"; then
            # Nested format — replace the indented default: line
            sed_inplace "s|^\([[:space:]]*default:\).*|\1 $MODEL|" "$CONFIG_FILE"
        else
            # Flat format — replace the top-level model: line
            sed_inplace "s|^model:.*|model: $MODEL|" "$CONFIG_FILE"
        fi
        echo "  $PROFILE_NAME -> $MODEL"
    else
        echo "  WARNING: config.yaml not found at $CONFIG_FILE"
    fi

    # Update .env if it exists
    local ENV_FILE="$PROFILE_HOME/.env"
    if [ -f "$ENV_FILE" ]; then
        sed_inplace "s|^LLM_MODEL=.*|LLM_MODEL=$MODEL|" "$ENV_FILE"
    fi
}

restart_gateways() {
    echo ""
    echo "Restarting gateways..."
    echo "  Stop existing gateways first, then restart."
    echo "  Run: hermes gateway stop && hermes gateway"
    echo "  For each profile: hermes gateway --profile <name> &"
}

# ─── Parse Arguments ─────────────────────────────────────────────────────────

MODEL_INPUT="${1:-}"
PROFILE_TARGET="default"

if [[ "${2:-}" == "--profile" ]]; then
    PROFILE_TARGET="${3:-default}"
elif [[ "${2:-}" == "--all" ]]; then
    PROFILE_TARGET="all"
fi

# ─── Show Current State ──────────────────────────────────────────────────────

echo ""
echo "Current models:"
if [ -f "$HERMES_HOME/config.yaml" ]; then
    CURRENT_DEFAULT=$(read_model "$HERMES_HOME/config.yaml")
    echo "  Default profile: $CURRENT_DEFAULT"
fi

for profile_dir in "$HERMES_HOME/profiles"/*/; do
    if [ -d "$profile_dir" ] && [ -f "$profile_dir/config.yaml" ]; then
        profile_name=$(basename "$profile_dir")
        current_model=$(read_model "$profile_dir/config.yaml")
        echo "  $profile_name: $current_model"
    fi
done

# ─── No Model Specified — Show Usage ─────────────────────────────────────────

if [[ -z "$MODEL_INPUT" ]]; then
    echo ""
    echo "Usage: $0 <model-id-or-preset> [--profile <name>|--all]"
    echo ""
    echo "Available presets (edit this script to customize):"
    for key in "${!PRESETS[@]}"; do
        echo "  $key     — ${PRESETS[$key]}"
    done
    echo ""
    echo "Or pass a raw model ID (e.g., openai/gpt-5.4-nano)."
    echo "See model-policy.md for available models and selection policy."
    exit 0
fi

# ─── Resolve Model ──────────────────────────────────────────────────────────

# Check if input is a preset name
MODEL="${PRESETS[$MODEL_INPUT]:-}"
if [[ -z "$MODEL" ]]; then
    # Not a preset — treat as a raw model ID
    MODEL="$MODEL_INPUT"
fi

echo ""
echo "Switching to: $MODEL"

# ─── Apply Switch ────────────────────────────────────────────────────────────

if [[ "$PROFILE_TARGET" == "default" ]]; then
    switch_profile "$HERMES_HOME" "$MODEL" "default"
elif [[ "$PROFILE_TARGET" == "all" ]]; then
    switch_profile "$HERMES_HOME" "$MODEL" "default"
    for profile_dir in "$HERMES_HOME/profiles"/*/; do
        if [ -d "$profile_dir" ]; then
            profile_name=$(basename "$profile_dir")
            switch_profile "$profile_dir" "$MODEL" "$profile_name"
        fi
    done
else
    # Named profile
    PROFILE_DIR="$HERMES_HOME/profiles/$PROFILE_TARGET"
    if [ -d "$PROFILE_DIR" ]; then
        switch_profile "$PROFILE_DIR" "$MODEL" "$PROFILE_TARGET"
    else
        echo "ERROR: Profile not found at $PROFILE_DIR"
        exit 1
    fi
fi

# ─── Restart Prompt ──────────────────────────────────────────────────────────

restart_gateways
