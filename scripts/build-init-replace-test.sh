#!/usr/bin/env bash
set -euo pipefail
KIT=/home/mkla1111/s9-port-build/port-kit
OUT="$KIT/artifacts/UN1CA-init-replace-context-test-sign.zip"
WORK=$(mktemp -d /tmp/initreplace.XXXXXX)
trap 'rm -rf "$WORK"' EXIT
mkdir -p "$WORK/META-INF/com/google/android" "$WORK/initfix"
cp "$KIT/workspace/un1ca/out/target/star2lte/work_dir/system/system/bin/init" "$WORK/initfix/init"
unzip -p "$KIT/workspace/un1ca/out/UN1CA-system-init-test.zip" META-INF/com/google/android/update-binary > "$WORK/META-INF/com/google/android/update-binary"
chmod 0755 "$WORK/META-INF/com/google/android/update-binary"
cat > "$WORK/initfix/install.sh" <<'SH'
#!/sbin/sh
set -u
SYS=/dev/block/platform/11120000.ufs/by-name/SYSTEM
MNT=/mnt/portkit-system
mkdir -p "$MNT" || exit 1
mount -t ext4 -o rw "$SYS" "$MNT" || exit 2
OLD="$MNT/system/bin/init"
if [ -f "$OLD" ] && [ ! -f /cache/portkit-init-before.bin ]; then
  cp "$OLD" /cache/portkit-init-before.bin || exit 3
fi
cp /tmp/initfix/init "$OLD" || exit 4
chown 0:2000 "$OLD" || exit 5
chmod 0755 "$OLD" || exit 6
chcon u:object_r:init_exec:s0 "$OLD" || exit 7
sync
umount "$MNT" || exit 8
echo "Android16 init replaced and labelled init_exec; original backup preserved"
exit 0
SH
chmod 0755 "$WORK/initfix/install.sh"
cat > "$WORK/META-INF/com/google/android/updater-script" <<'EDIFY'
ui_print("Replacing Android16 init with matching build output");
run_program("/sbin/mkdir", "-p", "/tmp/initfix") == 0 || abort("EINIT: temp directory failed");
package_extract_file("initfix/init", "/tmp/initfix/init");
package_extract_file("initfix/install.sh", "/tmp/initfix/install.sh");
run_program("/sbin/chmod", "0755", "/tmp/initfix/install.sh") == 0 || abort("EINIT: chmod failed");
run_program("/sbin/sh", "/tmp/initfix/install.sh") == 0 || abort("EINIT: replacement failed");
ui_print("Android16 init replaced");
EDIFY
UNSIGNED="$WORK/unsigned.zip"
(cd "$WORK" && zip -q -X "$UNSIGNED" META-INF/com/google/android/update-binary META-INF/com/google/android/updater-script initfix/init initfix/install.sh)
"$KIT/workspace/un1ca/out/tools/bin/signapk" -w "$KIT/private/ota/portkit_ota.x509.pem" "$KIT/private/ota/portkit_ota.pk8" "$UNSIGNED" "$OUT"
sha256sum "$OUT"
unzip -tq "$OUT"
ls -lh "$OUT"
