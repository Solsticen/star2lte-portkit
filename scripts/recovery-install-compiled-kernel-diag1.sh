#!/sbin/sh
set -eu
IMAGE=$1
SIZE=$2
NEW=$3
BOOT=/dev/block/platform/11120000.ufs/by-name/BOOT
OLD=36b7dc33fe583e468eaec93f0ce589d1b0f337a1889f7434ef35e0f5769226e8
case "$IMAGE" in /sdcard/UN1CA-compiled-kernel-diag1-twrp.img) ;; *) exit 1 ;; esac
case "$SIZE" in ''|*[!0-9]*) exit 1 ;; esac
case "$NEW" in ''|*[!0-9a-f]*) exit 1 ;; esac
[ "${#NEW}" = 64 ]
[ "$(getprop ro.product.device)" = star2lte ]
[ -x /sbin/twrp ]
[ "$(blockdev --getsize64 "$BOOT")" = 57671680 ]
[ "$SIZE" -gt 10000000 ] && [ "$SIZE" -lt 57671680 ]
[ "$(wc -c < "$IMAGE")" = "$SIZE" ]
[ "$(sha256sum "$IMAGE" | cut -d ' ' -f 1)" = "$NEW" ]
[ "$(head -c 48826384 "$BOOT" | sha256sum | cut -d ' ' -f 1)" = "$OLD" ]
BACKUP=/sdcard/portkit-before-compiled-kernel-diag1.img
if [ ! -f "$BACKUP" ]; then
    dd if="$BOOT" of="$BACKUP" bs=1048576
    sync
fi
[ "$(wc -c < "$BACKUP")" = 57671680 ]
[ "$(head -c 48826384 "$BACKUP" | sha256sum | cut -d ' ' -f 1)" = "$OLD" ]
dd if="$IMAGE" of="$BOOT" bs=4096 conv=fsync
sync
[ "$(head -c "$SIZE" "$BOOT" | sha256sum | cut -d ' ' -f 1)" = "$NEW" ]
echo "Compiled kernel/TWRP diagnostic verified: $NEW"
