#!/usr/bin/env bash
set -euo pipefail
# shellcheck disable=SC1091
source "$(dirname "$0")/lib.sh"
require_linux

# shellcheck disable=SC1091
source /etc/os-release
[ "${ID:-}" = ubuntu ] && [ "${VERSION_ID:-}" = 24.04 ] || die "Ubuntu 24.04 LTS is required"

log "installing host dependencies"
sudo apt-get update
sudo DEBIAN_FRONTEND=noninteractive apt-get install -y --no-install-recommends \
    attr bc brotli build-essential ca-certificates ccache clang cmake cpio curl \
    default-jdk file fuse3 git git-lfs jq libbrotli-dev libfuse3-dev liblz4-dev \
    liblzma-dev libssl-dev libusb-1.0-0-dev libzstd-dev lz4 make ninja-build openssl \
    p7zip-full perl protobuf-compiler python3 python3-pip python3-venv rsync \
    sudo unzip uuid-dev xxd zip zlib1g-dev zstd

sudo modprobe fuse || true
[ -e /dev/fuse ] || die "/dev/fuse is still unavailable"
log "Ubuntu dependencies installed"
