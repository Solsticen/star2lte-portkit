#!/sbin/sh
set -eu
BOOT=/dev/block/platform/11120000.ufs/by-name/BOOT
IMAGE=/sdcard/UN1CA-dsack-recovery-probe.img
NEW=36b7dc33fe583e468eaec93f0ce589d1b0f337a1889f7434ef35e0f5769226e8
OLD=adcf0add118b37a4e9068bb5c487817b9b625426c5a0eb1947bcb1d2434236cf
[ "$(getprop ro.product.device)" = star2lte ]
[ "$(blockdev --getsize64 "$BOOT")" = 57671680 ]
[ "$(wc -c < "$IMAGE")" = 48826384 ]
[ "$(sha256sum "$IMAGE" | cut -d ' ' -f 1)" = "$NEW" ]
[ "$(head -c 32665616 "$BOOT" | sha256sum | cut -d ' ' -f 1)" = "$OLD" ]
BACKUP=/sdcard/portkit-before-dsack-recovery-probe.img
if [ ! -f "$BACKUP" ]; then
    dd if="$BOOT" of="$BACKUP" bs=1048576
    sync
fi
[ "$(wc -c < "$BACKUP")" = 57671680 ]
[ "$(head -c 32665616 "$BACKUP" | sha256sum | cut -d ' ' -f 1)" = "$OLD" ]
dd if="$IMAGE" of="$BOOT" bs=4096 conv=fsync
sync
[ "$(head -c 48826384 "$BOOT" | sha256sum | cut -d ' ' -f 1)" = "$NEW" ]
echo 'DSACK/TWRP kernel probe verified in BOOT; RECOVERY remains unchanged'
