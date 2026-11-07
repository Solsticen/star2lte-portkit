#!/usr/bin/env bash
set -euo pipefail

KIT_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd -P)"
export KIT_ROOT

set -a
# shellcheck disable=SC1091
source "$KIT_ROOT/config/project.env"
set +a

SOURCE_DIR="${SOURCE_DIR:-$KIT_ROOT/workspace/un1ca}"
export SOURCE_DIR
PYTHON_BIN="${PYTHON_BIN:-python3}"
export PYTHON_BIN

if [ -z "${JAVA_HOME:-}" ] && [ -x /usr/lib/jvm/java-21-openjdk/bin/java ]; then
    JAVA_HOME=/usr/lib/jvm/java-21-openjdk
    export JAVA_HOME
    PATH="$JAVA_HOME/bin:$PATH"
    export PATH
fi

log() { printf '\n==> %s\n' "$*"; }
die() { printf 'ERROR: %s\n' "$*" >&2; exit 1; }

require_linux()
{
    [ "$(uname -s)" = "Linux" ] || die "this stage requires Linux"
}

host_kind()
{
    # shellcheck disable=SC1091
    source /etc/os-release
    if [ "${ID:-}" = "ubuntu" ] && [ "${VERSION_ID:-}" = "$PORTKIT_UBUNTU_VERSION" ]; then
        printf '%s\n' ubuntu
    elif [ "${ID:-}" = "cachyos" ] && [[ " ${ID_LIKE:-} " == *" arch "* ]]; then
        printf '%s\n' cachyos
    else
        die "supported hosts are Ubuntu $PORTKIT_UBUNTU_VERSION or the audited CachyOS profile; found ${PRETTY_NAME:-unknown}"
    fi
}

require_java21()
{
    command -v java >/dev/null || die "Java $PORTKIT_JAVA_MAJOR is required"
    command -v javac >/dev/null || die "JDK $PORTKIT_JAVA_MAJOR is required"
    JAVA_MAJOR="$(java -version 2>&1 | awk -F '[\".]' '/version/ {print $2; exit}')"
    [ "$JAVA_MAJOR" = "$PORTKIT_JAVA_MAJOR" ] || die "Java $PORTKIT_JAVA_MAJOR is required; found ${JAVA_MAJOR:-unknown}"
}

write_package_inventory()
{
    if command -v dpkg-query >/dev/null; then
        dpkg-query -W -f='${binary:Package}\t${Version}\n' | LC_ALL=C sort
    elif command -v pacman >/dev/null; then
        pacman -Q | awk '{print $1 "\t" $2}' | LC_ALL=C sort
    else
        die "no supported package inventory command is available"
    fi
}

require_source()
{
    [ -f "$SOURCE_DIR/unica/configs/version.sh" ] || die "UN1CA source is not prepared at $SOURCE_DIR"
    [ "$(git -C "$SOURCE_DIR" rev-parse HEAD)" = "$PORTKIT_BASE_COMMIT" ] || die "source commit is not locked"
}

load_buildenv()
{
    require_source
    export PORTKIT_SOURCE_PROFILE PORTKIT_TRUST_PROFILE PORTKIT_ENABLE_KERNELSU
    export PORTKIT_EXT4_KERNEL_SHA256="9a6bad44f3a1a14d43f108fcebeeedfc1b924685f7f13931d902077bceb5c072"
    export EXYNOS9810_KERNEL_ZIP="$KIT_ROOT/assets/kernel/DS-ACK-V1.12-08.05.2026-Enforcing-OneUI7.zip"
    export EXYNOS9810_KERNEL_NAME="DS-ACK v1.12 Enforcing OneUI7 (no KernelSU)"
    export PORTKIT_OTA_KEY_PREFIX="$KIT_ROOT/private/ota/portkit_ota"
    [ -f "${PORTKIT_OTA_KEY_PREFIX}.pk8" ] || die "private OTA signing key is missing"
    # UN1CA's buildenv probes SRC_DIR before assigning it.  All port-kit
    # stages run with nounset enabled, so seed the locked source root first.
    export SRC_DIR="$SOURCE_DIR"
    # shellcheck disable=SC1091
    # Release mode is required here. UN1CA skips recovery ZIP signing in
    # debug mode, which would silently bypass PORTKIT_OTA_KEY_PREFIX.
    source "$SOURCE_DIR/buildenv.sh" --fs-type "$PORTKIT_FS_TYPE" "$PORTKIT_TARGET"
    # buildenv exposes the dispatcher as an alias.  Aliases are not expanded
    # in these non-interactive stage scripts, so provide the same dispatcher
    # as a shell function.
    unica() { run_cmd "$@"; }
    [ "$DEBUG" = "false" ] || die "trusted builds must run with DEBUG=false"
}
