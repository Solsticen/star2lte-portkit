#!/usr/bin/env bash
set -euo pipefail
# shellcheck disable=SC1091
source "$(dirname "$0")/lib.sh"
require_linux
require_java21

MODE="${1:-control}"
case "$MODE" in
    control) ;;
    feature)
        [ -f "$KIT_ROOT/generated/s26-feature-pack.approved.tsv" ] || die "feature mode requires an approved S26 allowlist"
        "$PYTHON_BIN" "$KIT_ROOT/tools/portkit.py" validate-feature-pack --source "$SOURCE_DIR"
        ;;
    *) die "usage: $0 [control|feature]" ;;
esac

# Set this before patch-source. UN1CA executes module customizers in a child
# environment that does not reliably preserve arbitrary shell variables; the
# source marker written by portkit.py is the authoritative build-mode switch.
export PORTKIT_BUILD_MODE="$MODE"

[ -f "$KIT_ROOT/generated/s26-identity/system.prop" ] || die "run 05-extract-inventory.sh first"
"$PYTHON_BIN" "$KIT_ROOT/tools/portkit.py" patch-source --source "$SOURCE_DIR"
load_buildenv

export UN1CA_APKTOOL_JOBS="${UN1CA_APKTOOL_JOBS:-4}"
export PORTKIT_BUILD_MODE="$MODE"
log "building $MODE ROM ($PORTKIT_FS_TYPE, trusted profile)"
unica make_rom --clean-work-dir --build-rom-zip --fs-type "$PORTKIT_FS_TYPE"

"$PYTHON_BIN" "$KIT_ROOT/tools/portkit.py" verify-workdir --work "$WORK_DIR"
FLASH_ZIP="$(find "$OUT_DIR" -maxdepth 1 -type f -name "UN1CA_*_${PORTKIT_TARGET}*-sign.zip" -printf '%T@\t%p\n' | sort -rn | head -n 1 | cut -f 2-)"
[ -n "$FLASH_ZIP" ] || die "no signed flashable ZIP was produced"
"$PYTHON_BIN" "$KIT_ROOT/tools/portkit.py" verify-zip --zip "$FLASH_ZIP"

mkdir -p "$KIT_ROOT/artifacts"
cp -a "$FLASH_ZIP" "$KIT_ROOT/artifacts/"
sha256sum "$KIT_ROOT/artifacts/$(basename "$FLASH_ZIP")" > "$KIT_ROOT/artifacts/$(basename "$FLASH_ZIP").sha256"
cp -a "$KIT_ROOT/generated/firmware-inventory.json" "$KIT_ROOT/artifacts/"
cp -a "$KIT_ROOT/generated/compatibility-gate.json" "$KIT_ROOT/artifacts/"
cp -a "$KIT_ROOT/generated/s26-identity.json" "$KIT_ROOT/artifacts/"
cp -a "$KIT_ROOT/generated/s26-feature-signers.json" "$KIT_ROOT/artifacts/"
cp -a "$SOURCE_DIR/.portkit-patched.json" "$KIT_ROOT/artifacts/"
cp -a "$KIT_ROOT/manifests/kit-code-lock.json" "$KIT_ROOT/artifacts/"
cp -a "$KIT_ROOT/manifests/source-lock.json" "$KIT_ROOT/artifacts/"
cp -a "$KIT_ROOT/manifests/asset-lock.json" "$KIT_ROOT/artifacts/"
cp -a "$KIT_ROOT/manifests/feature-pack-policy.json" "$KIT_ROOT/artifacts/"
cp -a "$KIT_ROOT/manifests/firmware-sealed.json" "$KIT_ROOT/artifacts/"
cp -a "$KIT_ROOT/manifests/signing-key.json" "$KIT_ROOT/artifacts/"
cp -a "$KIT_ROOT/private/ota/portkit_ota.x509.pem" "$KIT_ROOT/artifacts/"
if [ "$MODE" = "feature" ]; then
    cp -a "$KIT_ROOT/generated/s26-feature-pack.approved.tsv" "$KIT_ROOT/artifacts/"
fi
{
    printf 'build_mode=%s\n' "$MODE"
    printf 'source_commit=%s\n' "$(git -C "$SOURCE_DIR" rev-parse HEAD)"
    printf 'kernel=%s\n' "$(uname -a)"
    "$PYTHON_BIN" --version
    java -version 2>&1
    clang --version | head -n 1
    cat /etc/os-release
    printf '\n[storage]\n'
    df -hT "$KIT_ROOT"
    printf '\n[packages]\n'
    write_package_inventory
} > "$KIT_ROOT/artifacts/build-host.txt"
log "verified ROM copied to $KIT_ROOT/artifacts"
