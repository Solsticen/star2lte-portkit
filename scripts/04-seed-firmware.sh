#!/usr/bin/env bash
set -euo pipefail
# shellcheck disable=SC1091
source "$(dirname "$0")/lib.sh"
require_linux
require_source

ARGS=()
[ "${1:-}" = "--force" ] && ARGS+=(--force)
"$PYTHON_BIN" "$KIT_ROOT/tools/portkit.py" seed-firmware --source "$SOURCE_DIR" "${ARGS[@]}"

