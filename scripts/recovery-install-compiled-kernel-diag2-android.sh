#!/sbin/sh
set -eu
IMAGE=/sdcard/UN1CA-compiled-kernel-diag2-android.img
SIZE=38973456
NEW=0d206a2a6492661497e133acbeb38e6df1d68ac9887b8ba3dd937ab7cd6c42c3
BOOT=/dev/block/platform/11120000.ufs/by-name/BOOT
OLD=e8b56c57271bf58a18eb79efc6343f606277a8a5930db324dc38207dd8007a20
[ "$(getprop ro.product.device)" = star2lte ]
[ -x /sbin/twrp ]
[ "$(uname -r)" = 4.9.337-portkit-diag2-G965F ]
[ "$(blockdev --getsize64 "$BOOT")" = 57671680 ]
[ "$(wc -c < "$IMAGE")" = "$SIZE" ]
[ "$(sha256sum "$IMAGE" | cut -d ' ' -f 1)" = "$NEW" ]
[ "$(head -c 54607888 "$BOOT" | sha256sum | cut -d ' ' -f 1)" = "$OLD" ]
BACKUP=/sdcard/portkit-before-diag2-android.img
if [ ! -f "$BACKUP" ]; then
    dd if="$BOOT" of="$BACKUP" bs=1048576
    sync
fi
[ "$(wc -c < "$BACKUP")" = 57671680 ]
[ "$(head -c 54607888 "$BACKUP" | sha256sum | cut -d ' ' -f 1)" = "$OLD" ]
dd if="$IMAGE" of="$BOOT" bs=4096 conv=fsync
sync
[ "$(head -c "$SIZE" "$BOOT" | sha256sum | cut -d ' ' -f 1)" = "$NEW" ]
echo "Compiled kernel/Android diagnostic verified: $NEW"
