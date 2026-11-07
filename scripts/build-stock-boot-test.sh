#!/usr/bin/env bash
set -euo pipefail
KIT=/home/mkla1111/s9-port-build/port-kit
OUT="$KIT/artifacts/UN1CA-stock-g965f-boot-only-test-sign.zip"
WORK=$(mktemp -d /tmp/stockboot.XXXXXX)
trap 'rm -rf "$WORK"' EXIT
mkdir -p "$WORK/META-INF/com/google/android" "$WORK/bootfix"
cp "$KIT/inspect/G965F-stock-boot-novfy.img" "$WORK/bootfix/stock-boot.img"
unzip -p "$KIT/workspace/un1ca/out/UN1CA-system-init-test.zip" META-INF/com/google/android/update-binary > "$WORK/META-INF/com/google/android/update-binary"
chmod 0755 "$WORK/META-INF/com/google/android/update-binary"
cat > "$WORK/bootfix/install.sh" <<'SH'
#!/sbin/sh
set -u
BOOT=/dev/block/platform/11120000.ufs/by-name/BOOT
[ -e "$BOOT" ] || BOOT="$(find /dev/block/platform -iname BOOT -o -iname boot | head -n 1)"
[ -n "$BOOT" ] && [ -e "$BOOT" ] || exit 1
size="$(blockdev --getsize64 "$BOOT" 2>/dev/null || echo 0)"
stock_size="$(wc -c < /tmp/bootfix/stock-boot.img)"
case "$size" in ''|*[!0-9]*) size=0;; esac
[ "$size" -gt 0 ] && [ "$stock_size" -le "$size" ] || exit 1
dd if=/tmp/bootfix/stock-boot.img of="$BOOT" bs=4096 conv=fsync || exit 1
sync
echo "Stock G965F BOOT written"
exit 0
SH
chmod 0755 "$WORK/bootfix/install.sh"
cat > "$WORK/META-INF/com/google/android/updater-script" <<'EDIFY'
ui_print("Installing stock G965F boot test");
run_program("/sbin/mkdir", "-p", "/tmp/bootfix") == 0 || abort("EBOOT: temp directory failed");
package_extract_file("bootfix/stock-boot.img", "/tmp/bootfix/stock-boot.img");
package_extract_file("bootfix/install.sh", "/tmp/bootfix/install.sh");
run_program("/sbin/chmod", "0755", "/tmp/bootfix/install.sh") == 0 || abort("EBOOT: chmod failed");
run_program("/sbin/sh", "/tmp/bootfix/install.sh") == 0 || abort("EBOOT: stock boot write failed");
ui_print("Stock G965F BOOT written");
EDIFY
UNSIGNED="$WORK/unsigned.zip"
(cd "$WORK" && zip -q -X "$UNSIGNED" META-INF/com/google/android/update-binary META-INF/com/google/android/updater-script bootfix/stock-boot.img bootfix/install.sh)
"$KIT/workspace/un1ca/out/tools/bin/signapk" -w "$KIT/private/ota/portkit_ota.x509.pem" "$KIT/private/ota/portkit_ota.pk8" "$UNSIGNED" "$OUT"
sha256sum "$OUT"
unzip -tq "$OUT"
ls -lh "$OUT"
