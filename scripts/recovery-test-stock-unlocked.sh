#!/sbin/sh
set -eu
BASE=/dev/block/platform/11120000.ufs/by-name
IMAGE=/sdcard/UN1CA-stock-unlocked-enforcing-boot.img
NEW=972e2091663de136858255b571aa73135e4ca054848d226db51df6a281e8b577
OLD=fa76fdecebc547ae3bc6c9713fd8220114cca10f4ec6c3a98aa10741fae4e72b
[ "$(getprop ro.product.device)" = star2lte ]
[ "$(getprop ro.boot.verifiedbootstate)" = orange ]
[ "$(blockdev --getsize64 "$BASE/BOOT")" = 57671680 ]
[ "$(wc -c < "$IMAGE")" = 33757728 ]
[ "$(sha256sum "$IMAGE" | cut -d ' ' -f 1)" = "$NEW" ]
[ "$(head -c 38819856 "$BASE/BOOT" | sha256sum | cut -d ' ' -f 1)" = "$OLD" ]
BACKUP=/sdcard/portkit-dsack-before-stock-unlocked.img
if [ ! -f "$BACKUP" ]; then
    dd if="$BASE/BOOT" of="$BACKUP" bs=1048576
    sync
fi
[ "$(wc -c < "$BACKUP")" = 57671680 ]
[ "$(head -c 38819856 "$BACKUP" | sha256sum | cut -d ' ' -f 1)" = "$OLD" ]
dd if="$IMAGE" of="$BASE/BOOT" bs=4096 conv=fsync
sync
[ "$(head -c 33757728 "$BASE/BOOT" | sha256sum | cut -d ' ' -f 1)" = "$NEW" ]
echo 'Stock Enforcing BOOT with actual unlocked state verified; DSACK BOOT preserved'
