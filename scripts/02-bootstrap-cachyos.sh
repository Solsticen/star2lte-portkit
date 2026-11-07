#!/usr/bin/env bash
set -euo pipefail
# shellcheck disable=SC1091
source "$(dirname "$0")/lib.sh"
require_linux
[ "$(host_kind)" = cachyos ] || die "this bootstrap is only for CachyOS"

PYTHON_VERSION="$($PYTHON_BIN -c 'import platform; print(platform.python_version())')"
[ "$PYTHON_VERSION" = "$PORTKIT_CACHYOS_PYTHON_VERSION" ] || \
    die "audited CachyOS host requires Python $PORTKIT_CACHYOS_PYTHON_VERSION; found $PYTHON_VERSION"

log "installing CachyOS/Arch host dependencies"
sudo pacman -S --needed --noconfirm \
    7zip attr base-devel bc brotli ca-certificates ccache clang cmake cpio curl \
    file fuse3 git git-lfs jdk21-openjdk jq libarchive libusb lz4 make meson ninja \
    openssl perl protobuf python python-pip rsync sudo unzip util-linux-libs \
    vim zip zlib-ng-compat zstd

sudo modprobe fuse || true
[ -e /dev/fuse ] || die "/dev/fuse is still unavailable"
require_java21
command -v 7z >/dev/null || die "7z is unavailable after bootstrap"
command -v xxd >/dev/null || die "xxd is unavailable after bootstrap"
command -v zip >/dev/null || die "zip is unavailable after bootstrap"
log "CachyOS dependencies installed"
