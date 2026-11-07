#!/sbin/sh
set -eu
SYS=/mnt/portkit-init-mount-fix
BASE=/dev/block/platform/11120000.ufs/by-name
FILE=$SYS/system/bin/init
PAYLOAD=/cache/portkit-init-mount-errors
BACKUP=/cache/portkit-init-before-mount-errors.bin
OLD=c16260b86d386b2cb7313fb014e575fa96e1c63de7fe7884fdcecaffda6d2b21
NEW=1d84c4adb9e447596f63d93fc36cb57606d98d62518a9ae6b11bbabd55e5fabf
[ "$(getprop ro.product.device)" = star2lte ]
[ "$(sha256sum "$PAYLOAD" | cut -d ' ' -f 1)" = "$NEW" ]
mkdir -p "$SYS"
mountpoint -q "$SYS" || mount -t ext4 -o rw "$BASE/SYSTEM" "$SYS"
trap 'umount "$SYS" 2>/dev/null || true' EXIT
[ "$(sha256sum "$FILE" | cut -d ' ' -f 1)" = "$OLD" ]
if [ ! -f "$BACKUP" ]; then
    cp -p "$FILE" "$BACKUP"
fi
[ "$(sha256sum "$BACKUP" | cut -d ' ' -f 1)" = "$OLD" ]
cp "$PAYLOAD" "$FILE"
chown 0:2000 "$FILE"
chmod 0750 "$FILE"
chcon u:object_r:init_exec:s0 "$FILE"
sync
[ "$(sha256sum "$FILE" | cut -d ' ' -f 1)" = "$NEW" ]
ls -lZ "$FILE"
echo 'Init mount metadata error handling patch verified; original binary preserved'
