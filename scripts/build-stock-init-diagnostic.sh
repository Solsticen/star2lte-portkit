#!/usr/bin/env bash
set -euo pipefail
KIT=/home/mkla1111/s9-port-build/port-kit
OUT="$KIT/artifacts/UN1CA-android16-stock-boot-diagnostic-sign.zip"
WORK=$(mktemp -d /tmp/stock-init-diagnostic.XXXXXX)
trap 'rm -rf "$WORK"' EXIT
mkdir -p "$WORK/META-INF/com/google/android" "$WORK/diagnostic"
cp "$KIT/inspect/G965F-stock-boot-novfy.img" "$WORK/diagnostic/boot.img"
EXPECTED=6c641147a2672e9e5905d3dc91a449a8b1692dc85ed8f1b4683e2a77d87f938a
ACTUAL=$(sha256sum "$WORK/diagnostic/boot.img" | cut -d ' ' -f 1)
[ "$ACTUAL" = "$EXPECTED" ] || { echo 'Unexpected stock diagnostic BOOT' >&2; exit 1; }
unzip -p "$KIT/workspace/un1ca/out/UN1CA-system-init-test.zip" META-INF/com/google/android/update-binary > "$WORK/META-INF/com/google/android/update-binary"
chmod 0755 "$WORK/META-INF/com/google/android/update-binary"
cat > "$WORK/diagnostic/install.sh" <<'SH'
#!/sbin/sh
set -eu
BOOT=/dev/block/platform/11120000.ufs/by-name/BOOT
BACKUP=/sdcard/portkit-boot-before-stockdiag.img
IMAGE=/tmp/portkit-stockdiag/boot.img
EXPECTED=6c641147a2672e9e5905d3dc91a449a8b1692dc85ed8f1b4683e2a77d87f938a
size=$(blockdev --getsize64 "$BOOT")
[ "$size" = 57671680 ] || { echo 'Unexpected S9+ BOOT geometry'; exit 1; }
image_size=$(wc -c < "$IMAGE")
[ "$image_size" -le "$size" ] || { echo 'Image too large'; exit 1; }
actual=$(sha256sum "$IMAGE" | cut -d ' ' -f 1)
[ "$actual" = "$EXPECTED" ] || { echo 'Diagnostic payload hash mismatch'; exit 1; }
if [ ! -f "$BACKUP" ]; then
    dd if="$BOOT" of="$BACKUP" bs=1048576 || exit 1
    sync
fi
[ "$(wc -c < "$BACKUP")" = "$size" ] || { echo 'Incomplete backup'; exit 1; }
echo "BOOT backup: $BACKUP"
sha256sum "$BACKUP"
dd if="$IMAGE" of="$BOOT" bs=4096 conv=fsync || exit 1
sync
written=$(head -c "$image_size" "$BOOT" | sha256sum | cut -d ' ' -f 1)
[ "$written" = "$EXPECTED" ] || { echo 'BOOT readback mismatch'; exit 1; }
echo 'Stock diagnostic BOOT verified; Android16 SYSTEM retained'
SH
chmod 0755 "$WORK/diagnostic/install.sh"
cat > "$WORK/META-INF/com/google/android/updater-script" <<'EDIFY'
ui_print("Android16 boot diagnostic: preserve SYSTEM, back up BOOT");
assert(getprop("ro.product.device") == "star2lte");
run_program("/sbin/mkdir", "-p", "/tmp/portkit-stockdiag") == 0 || abort("EDBG: mkdir failed");
package_extract_file("diagnostic/boot.img", "/tmp/portkit-stockdiag/boot.img");
package_extract_file("diagnostic/install.sh", "/tmp/portkit-stockdiag/install.sh");
run_program("/sbin/sh", "/tmp/portkit-stockdiag/install.sh") == 0 || abort("EDBG: BOOT diagnostic failed");
ui_print("Diagnostic BOOT verified; reboot to capture init failure");
EDIFY
(cd "$WORK" && zip -q -X "$WORK/unsigned.zip" META-INF/com/google/android/update-binary META-INF/com/google/android/updater-script diagnostic/boot.img diagnostic/install.sh)
"$KIT/workspace/un1ca/out/tools/bin/signapk" -w "$KIT/private/ota/portkit_ota.x509.pem" "$KIT/private/ota/portkit_ota.pk8" "$WORK/unsigned.zip" "$OUT"
sha256sum "$OUT"
unzip -tq "$OUT"
ls -lh "$OUT"
