#!/usr/bin/env bash
set -euo pipefail
# shellcheck disable=SC1091
source "$(dirname "$0")/lib.sh"
require_linux
load_buildenv

log "extracting pinned S25 FE, S26+ and S9+ packages"
unica extract_fw

log "inventorying donors and generating exact S26+ identity"
"$PYTHON_BIN" "$KIT_ROOT/tools/portkit.py" inventory --source "$SOURCE_DIR"
"$PYTHON_BIN" "$KIT_ROOT/tools/portkit.py" generate-identity --source "$SOURCE_DIR"
"$PYTHON_BIN" "$KIT_ROOT/tools/portkit.py" patch-source --source "$SOURCE_DIR"

log "inventory ready in $KIT_ROOT/generated"
printf '%s\n' "Review s26-feature-pack.candidates.tsv before copying any S26-only app into the release allowlist."

