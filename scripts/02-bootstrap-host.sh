#!/usr/bin/env bash
set -euo pipefail
# shellcheck disable=SC1091
source "$(dirname "$0")/lib.sh"
require_linux

case "$(host_kind)" in
    ubuntu) exec "$(dirname "$0")/02-bootstrap-ubuntu.sh" ;;
    cachyos) exec "$(dirname "$0")/02-bootstrap-cachyos.sh" ;;
esac
