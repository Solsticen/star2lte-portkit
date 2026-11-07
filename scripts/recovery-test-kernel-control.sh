#!/sbin/sh
set -eu
BASE=/dev/block/platform/11120000.ufs/by-name
IMAGE=/sdcard/UN1CA-recovery-kernel-control-boot.img
NEW=adcf0add118b37a4e9068bb5c487817b9b625426c5a0eb1947bcb1d2434236cf
OLD=972e2091663de136858255b571aa73135e4ca054848d226db51df6a281e8b577
[ "$(getprop ro.product.device)" = star2lte ]
[ "$(getprop ro.boot.revision)" = 26 ]
[ "$(blockdev --getsize64 "$BASE/BOOT")" = 57671680 ]
[ "$(wc -c < "$IMAGE")" = 32665616 ]
[ "$(sha256sum "$IMAGE" | cut -d ' ' -f 1)" = "$NEW" ]
[ "$(head -c 33757728 "$BASE/BOOT" | sha256sum | cut -d ' ' -f 1)" = "$OLD" ]
BACKUP=/sdcard/portkit-stock-unlocked-before-kernel-control.img
if [ ! -f "$BACKUP" ]; then
    dd if="$BASE/BOOT" of="$BACKUP" bs=1048576
    sync
fi
[ "$(wc -c < "$BACKUP")" = 57671680 ]
[ "$(head -c 33757728 "$BACKUP" | sha256sum | cut -d ' ' -f 1)" = "$OLD" ]
dd if="$IMAGE" of="$BASE/BOOT" bs=4096 conv=fsync
sync
[ "$(head -c 32665616 "$BASE/BOOT" | sha256sum | cut -d ' ' -f 1)" = "$NEW" ]
echo 'Matching recovery kernel control BOOT verified; previous BOOT preserved'
