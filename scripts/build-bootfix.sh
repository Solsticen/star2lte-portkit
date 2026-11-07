#!/usr/bin/env bash
set -euo pipefail

KIT=/home/mkla1111/s9-port-build/port-kit
OUT="$KIT/artifacts/UN1CA-bootfix-stock-g965f-dsack-sign.zip"
WORK=$(mktemp -d /tmp/bootfix.XXXXXX)
trap 'rm -rf "$WORK"' EXIT
mkdir -p "$WORK/META-INF/com/google/android" "$WORK/bootfix"
cp "$KIT/inspect/G965F-stock-boot-novfy.img" "$WORK/bootfix/stock-boot.img"
unzip -p "$KIT/workspace/un1ca/out/UN1CA_3.2.0-null_25691001_star2lte-sign.zip" exynos9810/kernel.zip > "$WORK/bootfix/kernel.zip"
unzip -p "$KIT/workspace/un1ca/out/UN1CA-system-init-test.zip" META-INF/com/google/android/update-binary > "$WORK/META-INF/com/google/android/update-binary"
chmod 0755 "$WORK/META-INF/com/google/android/update-binary"
cat > "$WORK/bootfix/install.sh" <<'SH'
#!/sbin/sh
set -u
BOOT=/dev/block/platform/11120000.ufs/by-name/BOOT
[ -e "$BOOT" ] || BOOT="$(find /dev/block/platform -iname BOOT -o -iname boot | head -n 1)"
[ -n "$BOOT" ] && [ -e "$BOOT" ] || { echo "EBOOT: BOOT block missing"; exit 1; }
size="$(blockdev --getsize64 "$BOOT" 2>/dev/null || echo 0)"
stock_size="$(wc -c < /tmp/bootfix/stock-boot.img)"
case "$size" in ''|*[!0-9]*) size=0;; esac
[ "$size" -gt 0 ] && [ "$stock_size" -le "$size" ] || { echo "EBOOT: stock image does not fit"; exit 1; }
echo "Writing stock G965F boot base"
dd if=/tmp/bootfix/stock-boot.img of="$BOOT" bs=4096 conv=fsync || exit 1
sync
echo "Installing trusted DS-ACK kernel"
rm -rf /tmp/bootfix/floyd
mkdir -p /tmp/bootfix/floyd
unzip -o /tmp/bootfix/kernel.zip -d /tmp/bootfix/floyd >/dev/null || exit 1
chmod 0755 /tmp/bootfix/floyd/tools/* /tmp/bootfix/floyd/META-INF/com/google/android/update-binary
/sbin/sh /tmp/bootfix/floyd/META-INF/com/google/android/update-binary G965F 0 /tmp/bootfix/kernel.zip || exit 1
sync
echo "BOOT fix complete"
exit 0
SH
chmod 0755 "$WORK/bootfix/install.sh"
cat > "$WORK/META-INF/com/google/android/updater-script" <<'EDIFY'
ui_print("Installing stock G965F boot base");
run_program("/sbin/mkdir", "-p", "/tmp/bootfix") == 0 ||
  abort("EBOOT: temp directory failed");
package_extract_file("bootfix/stock-boot.img", "/tmp/bootfix/stock-boot.img");
package_extract_file("bootfix/kernel.zip", "/tmp/bootfix/kernel.zip");
package_extract_file("bootfix/install.sh", "/tmp/bootfix/install.sh");
run_program("/sbin/chmod", "0755", "/tmp/bootfix/install.sh") == 0 ||
  abort("EBOOT: chmod failed");
run_program("/sbin/sh", "/tmp/bootfix/install.sh") == 0 ||
  abort("EBOOT: boot fix failed");
ui_print("Trusted DS-ACK BOOT installed");
EDIFY
UNSIGNED="$WORK/unsigned.zip"
(cd "$WORK" && zip -q -X "$UNSIGNED" META-INF/com/google/android/update-binary META-INF/com/google/android/updater-script bootfix/stock-boot.img bootfix/kernel.zip bootfix/install.sh)
"$KIT/workspace/un1ca/out/tools/bin/signapk" -w "$KIT/private/ota/portkit_ota.x509.pem" "$KIT/private/ota/portkit_ota.pk8" "$UNSIGNED" "$OUT"
sha256sum "$OUT"
unzip -tq "$OUT"
ls -lh "$OUT"
