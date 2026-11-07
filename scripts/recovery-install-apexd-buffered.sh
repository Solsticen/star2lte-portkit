#!/sbin/sh
set -eu
SYS=/mnt/portkit-apex-fix
BASE=/dev/block/platform/11120000.ufs/by-name
FILE=$SYS/system/bin/apexd
PAYLOAD=/cache/portkit-apexd-buffered
OLD=d8aa88aae4ed0cba00394d2af877c42b2094299d77248b0af89c1f42f5b1e970
NEW=214f4e1dbfc879aca0d35c3e6a4c899a2bf9337478a86aa61bbd760f3b51ffce
[ "$(getprop ro.product.device)" = star2lte ]
[ "$(sha256sum "$PAYLOAD" | cut -d ' ' -f 1)" = "$NEW" ]
mkdir -p "$SYS"
mountpoint -q "$SYS" || mount -t ext4 -o rw "$BASE/SYSTEM" "$SYS"
trap 'umount "$SYS" 2>/dev/null || true' EXIT
[ "$(sha256sum "$FILE" | cut -d ' ' -f 1)" = "$OLD" ]
if [ ! -f /cache/portkit-apexd-before-buffered ]; then
    cp -p "$FILE" /cache/portkit-apexd-before-buffered
fi
[ "$(sha256sum /cache/portkit-apexd-before-buffered | cut -d ' ' -f 1)" = "$OLD" ]
cp "$PAYLOAD" "$FILE"
chown 0:2000 "$FILE"
chmod 0755 "$FILE"
chcon u:object_r:apexd_exec:s0 "$FILE"
sync
[ "$(sha256sum "$FILE" | cut -d ' ' -f 1)" = "$NEW" ]
ls -lZ "$FILE"
echo 'APEX backing-file buffered I/O patch verified; original binary preserved'
