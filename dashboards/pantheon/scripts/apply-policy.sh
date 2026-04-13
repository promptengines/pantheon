#!/bin/bash
# Pantheon Dashboard — apply-policy.sh — DEPRECATED.
#
# This script used to read a `pantheon-default-stack` YAML block from a
# `models.md` file and apply that stack (chat + compression + delegation)
# to a target profile's config.yaml.
#
# Deprecated because:
#   1. `models.md` has been retired and consolidated into `model-policy.md`.
#   2. There is no longer a single canonical "default stack" — each Deity
#      has its own stack, managed via `switch-model.sh`.
#
# Use `switch-model.sh` per profile instead:
#   bash dashboards/pantheon/scripts/switch-model.sh \
#        <profile> <model> <provider> <base_url>

set -uo pipefail

printf '{"ok":false,"deprecated":true,"error":"apply-policy.sh is deprecated. There is no longer a single canonical default stack — use switch-model.sh per profile. See model-policy.md."}\n'
exit 3
