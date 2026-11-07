#!/usr/bin/env bash
set -euo pipefail

# Build a small, fixed recovery overlay for the Android 15 Duhan/DS-ACK base.
# This deliberately does not replace SYSTEM, BOOT, VENDOR or ODM.  It is the
# safe compatibility path while the Android 16 system image is blocked by the
# legacy Exynos9810 kernel/userspace contract.

KIT_ROOT="$(cd "$(dirname "$0")/.." && pwd)"
DONOR_ROOT="${1:?usage: $0 /path/to/SM-S947B_EUX [output.zip] [safe-media|s26-identity]}"
OUTPUT="${2:-$KIT_ROOT/artifacts/DuhanROM-V4.3-S26-safe-media-sign.zip}"
IDENTITY_MODE="${3:-safe-media}"

case "$IDENTITY_MODE" in
    safe-media|s26-identity) ;;
    *) echo "identity mode must be safe-media or s26-identity" >&2; exit 1 ;;
esac

[ -d "$DONOR_ROOT/system/system/media" ] || {
    echo "S26 donor media directory is missing: $DONOR_ROOT/system/system/media" >&2
    exit 1
}

WORK="$(mktemp -d "${TMPDIR:-/tmp}/duhan-s26-overlay.XXXXXX")"
trap 'rm -rf "$WORK"' EXIT
mkdir -p "$WORK/META-INF/com/google/android" "$WORK/system/media"
cp -a "$DONOR_ROOT/system/system/media/." "$WORK/system/media/"

cat > "$WORK/META-INF/com/google/android/update-binary" <<'SH'
#!/sbin/sh
set -eu
OUTFD="$2"
ZIPFILE="$3"
IDENTITY_MODE="__IDENTITY_MODE__"
ui_print() {
    printf 'ui_print %s\nui_print\n' "$1" >&"$OUTFD"
}
BUSYBOX=/sbin/busybox
[ -x "$BUSYBOX" ] || BUSYBOX=/bin/busybox
TMP=/tmp/duhan-s26-overlay
rm -rf "$TMP"
mkdir -p "$TMP"
ui_print "Installing S26 safe media pack"
"$BUSYBOX" unzip -o "$ZIPFILE" 'system/*' -d "$TMP" >/dev/null
if ! "$BUSYBOX" mount | grep -q ' /system '; then
    "$BUSYBOX" mount /dev/block/platform/11120000.ufs/by-name/SYSTEM /system
fi
mkdir -p /system/system/media
cp -a "$TMP/system/media/." /system/system/media/
if [ "$IDENTITY_MODE" = "s26-identity" ] && [ -f /system/system/build.prop ]; then
    # Keep Android 15 and One UI 7 values.  Only the public model tuple is
    # changed so ordinary apps see the requested S26+ model; vendor/boot/HAL
    # properties remain the physical star2lte contract.
    for PROP in /system/system/build.prop /system/system_ext/etc/build.prop; do
        [ -f "$PROP" ] || continue
        sed -i \
            -e 's/^ro\.product\.system\.model=.*/ro.product.system.model=SM-S947B/' \
            -e 's/^ro\.product\.system\.device=.*/ro.product.system.device=m2s/' \
            -e 's/^ro\.product\.system\.name=.*/ro.product.system.name=m2sxxx/' \
            -e 's/^ro\.product\.system_ext\.model=.*/ro.product.system_ext.model=SM-S947B/' \
            -e 's/^ro\.product\.system_ext\.device=.*/ro.product.system_ext.device=m2s/' \
            -e 's/^ro\.product\.system_ext\.name=.*/ro.product.system_ext.name=m2sxxx/' \
            -e 's/^ro\.build\.flavor=.*/ro.build.flavor=m2sxxx-user/' "$PROP"
        printf '%s\n' \
            'ro.product.model=SM-S947B' \
            'ro.product.device=m2s' \
            'ro.product.name=m2sxxx' \
            'ro.product.brand=samsung' \
            'ro.product.manufacturer=samsung' >> "$PROP"
    done
    ui_print "Public app identity set to SM-S947B / m2sxxx"
fi
if command -v restorecon >/dev/null 2>&1; then
    restorecon -RF /system/system/media >/dev/null 2>&1 || true
fi
sync
ui_print "S26 media pack installed; Android 15 hardware base preserved"
exit 0
SH
sed -i "s/__IDENTITY_MODE__/$IDENTITY_MODE/g" "$WORK/META-INF/com/google/android/update-binary"
chmod 0755 "$WORK/META-INF/com/google/android/update-binary"

cat > "$WORK/META-INF/com/google/android/updater-script" <<'EDIFY'
ui_print("Duhan S26 safe media pack");
EDIFY

mkdir -p "$(dirname "$OUTPUT")"
UNSIGNED="$WORK/unsigned.zip"
rm -f "$OUTPUT" "$UNSIGNED"
(
    cd "$WORK"
    zip -q -X -r "$UNSIGNED" META-INF system
)
SIGNAPK="${SIGNAPK:-$KIT_ROOT/workspace/un1ca/out/tools/bin/signapk}"
CERT="${PORTKIT_OTA_CERT:-$KIT_ROOT/private/ota/portkit_ota.x509.pem}"
KEY="${PORTKIT_OTA_KEY:-$KIT_ROOT/private/ota/portkit_ota.pk8}"
[ -x "$SIGNAPK" ] || { echo "signapk not found: $SIGNAPK" >&2; exit 1; }
[ -f "$CERT" ] && [ -f "$KEY" ] || { echo "OTA signing key/certificate missing" >&2; exit 1; }
"$SIGNAPK" -w "$CERT" "$KEY" "$UNSIGNED" "$OUTPUT"
echo "created $OUTPUT"
sha256sum "$OUTPUT"
