#!/usr/bin/env bash
set -euo pipefail
SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd -P)"

MODE="${1:-prepare}"
case "$MODE" in
    prepare)
        "$SCRIPT_DIR/00-preflight.sh"
        "$SCRIPT_DIR/02-bootstrap-host.sh"
        "$SCRIPT_DIR/01-prepare-source.sh"
        "$SCRIPT_DIR/03-build-dependencies.sh"
        "$SCRIPT_DIR/04-seed-firmware.sh"
        "$SCRIPT_DIR/05-extract-inventory.sh"
        ;;
    control)
        "$SCRIPT_DIR/06-build-rom.sh" control
        ;;
    feature)
        "$SCRIPT_DIR/06-build-rom.sh" feature
        ;;
    all)
        "$0" prepare
        "$0" control
        ;;
    *)
        echo "usage: $0 {prepare|control|feature|all}" >&2
        exit 1
        ;;
esac
