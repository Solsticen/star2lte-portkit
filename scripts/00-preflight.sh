#!/usr/bin/env bash
set -euo pipefail
# shellcheck disable=SC1091
source "$(dirname "$0")/lib.sh"

SEAL=false
ALLOW_UNDERSIZED=false
FULL=true
for arg in "$@"; do
    case "$arg" in
        --seal-firmware) SEAL=true ;;
        --allow-undersized) ALLOW_UNDERSIZED=true ;;
        --quick) FULL=false ;;
        *) die "unknown option: $arg" ;;
    esac
done

command -v "$PYTHON_BIN" >/dev/null || die "python3 is required"

if $SEAL; then
    "$PYTHON_BIN" "$KIT_ROOT/tools/portkit.py" seal-firmware
fi

ARGS=()
$FULL && ARGS+=(--full)
"$PYTHON_BIN" "$KIT_ROOT/tools/portkit.py" verify-kit "${ARGS[@]}"

if [ "$(uname -s)" = "Linux" ]; then
    [ "$(uname -m)" = "x86_64" ] || die "VPS must be x86_64"
    HOST_KIND="$(host_kind)"
    PYTHON_VERSION="$($PYTHON_BIN -c 'import platform; print(platform.python_version())')"
    case "$HOST_KIND" in
        ubuntu)
            [[ "$PYTHON_VERSION" = "$PORTKIT_UBUNTU_PYTHON_SERIES".* ]] || \
                die "Ubuntu host requires Python $PORTKIT_UBUNTU_PYTHON_SERIES.x; found $PYTHON_VERSION"
            ;;
        cachyos)
            [ "$PYTHON_VERSION" = "$PORTKIT_CACHYOS_PYTHON_VERSION" ] || \
                die "audited CachyOS host requires Python $PORTKIT_CACHYOS_PYTHON_VERSION; found $PYTHON_VERSION"
            ;;
    esac

    CPUS="$(nproc)"
    RAM_GIB="$(( $(awk '/MemTotal/ {print $2}' /proc/meminfo) / 1024 / 1024 ))"
    mkdir -p "$KIT_ROOT/workspace"
    FREE_GIB="$(( $(df -Pk "$KIT_ROOT/workspace" | awk 'NR==2 {print $4}') / 1024 / 1024 ))"
    printf 'Host: %s, Python %s, %s CPU, %s GiB RAM, %s GiB free\n' \
        "$HOST_KIND" "$PYTHON_VERSION" "$CPUS" "$RAM_GIB" "$FREE_GIB"

    if ! $ALLOW_UNDERSIZED; then
        [ "$CPUS" -ge "$PORTKIT_MIN_CPUS" ] || die "need at least $PORTKIT_MIN_CPUS vCPU"
        [ "$RAM_GIB" -ge "$PORTKIT_MIN_RAM_GIB" ] || die "need at least $PORTKIT_MIN_RAM_GIB GiB RAM"
        [ "$FREE_GIB" -ge "$PORTKIT_MIN_FREE_GIB" ] || die "need at least $PORTKIT_MIN_FREE_GIB GiB free disk"
    fi
    [ -e /dev/fuse ] || die "/dev/fuse is unavailable; firmware EROFS extraction cannot run"
    command -v sudo >/dev/null || die "sudo is required by the extractor"
    sudo -n true 2>/dev/null || die "configure passwordless sudo for the build account"
    sudo -n losetup -f >/dev/null || die "an available loop device and privileged loop setup are required"
fi

log "preflight passed"
