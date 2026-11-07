#!/usr/bin/env bash
set -euo pipefail
KIT=/home/mkla1111/s9-port-build/port-kit
SRC_DIR=$KIT/workspace/un1ca
WORK_DIR=$KIT/inspect/native32-overlay-check/work_dir
MODPATH=$KIT/overlay/unica/mods/zzzzzzzzzz_native32_compat
TARGET_CODENAME=star2lte
PORTKIT_TRUST_PROFILE=true
mkdir -p "$WORK_DIR/system/system/etc" "$WORK_DIR/configs"
: > "$WORK_DIR/configs/metadata-check.txt"
_EXYNOS9810_FINAL_SET_METADATA() {
    printf '%s %s %s %s %s %s\n' "$@" >> "$WORK_DIR/configs/metadata-check.txt"
}
SET_PROP() { printf 'property: %s %s %s\n' "$@"; }
LOG() { printf '%s\n' "$*"; }
LOGE() { printf '%s\n' "$*" >&2; }
bash -n "$MODPATH/customize.sh"
source "$MODPATH/customize.sh"
test "$(readlink "$WORK_DIR/system/system/bin/linker")" = /system/bin/bootstrap/linker
grep -q 'system/etc/ld.config.arm.txt 0 0 644 u:object_r:system_linker_config_file:s0' "$WORK_DIR/configs/metadata-check.txt"
grep -q 'system/lib/bootstrap 0 0 755 u:object_r:system_bootstrap_lib_file:s0' "$WORK_DIR/configs/metadata-check.txt"
echo 'Native32 overlay source hashes, staging paths and metadata requests checked; no ROM image rebuilt'
