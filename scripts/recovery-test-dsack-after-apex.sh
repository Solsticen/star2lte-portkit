#!/sbin/sh
set -eu
BASE=/dev/block/platform/11120000.ufs/by-name
IMAGE=/sdcard/UN1CA-complete-dsack-enforcing-boot.img
BOOT_HASH=fa76fdecebc547ae3bc6c9713fd8220114cca10f4ec6c3a98aa10741fae4e72b
SYS=/mnt/portkit-dsack-apex-system
VEN=/mnt/portkit-dsack-apex-vendor
cleanup() { umount "$SYS" 2>/dev/null || true; umount "$VEN" 2>/dev/null || true; }
trap cleanup EXIT
[ "$(getprop ro.product.device)" = star2lte ]
[ "$(blockdev --getsize64 "$BASE/BOOT")" = 57671680 ]
[ "$(wc -c < "$IMAGE")" = 38819856 ]
[ "$(sha256sum "$IMAGE" | cut -d ' ' -f 1)" = "$BOOT_HASH" ]
mkdir -p "$SYS" "$VEN"
mount -t ext4 -o ro "$BASE/SYSTEM" "$SYS"
mount -t ext4 -o ro "$BASE/VENDOR" "$VEN"
[ "$(sha256sum "$SYS/system/bin/init" | cut -d ' ' -f 1)" = 1d84c4adb9e447596f63d93fc36cb57606d98d62518a9ae6b11bbabd55e5fabf ]
[ "$(sha256sum "$SYS/system/bin/apexd" | cut -d ' ' -f 1)" = 214f4e1dbfc879aca0d35c3e6a4c899a2bf9337478a86aa61bbd760f3b51ffce ]
[ "$(sha256sum "$VEN/etc/selinux/precompiled_sepolicy" | cut -d ' ' -f 1)" = 4062a455dc27d49aba1b86010ee9c625a95a777bdb4f5ea50bf04d654e0f1829 ]
cleanup
BACKUP=/sdcard/portkit-stock-control-before-dsack-apex.img
if [ ! -f "$BACKUP" ]; then
    dd if="$BASE/BOOT" of="$BACKUP" bs=1048576
    sync
fi
[ "$(wc -c < "$BACKUP")" = 57671680 ]
[ "$(head -c 33757728 "$BACKUP" | sha256sum | cut -d ' ' -f 1)" = eb6acdb9c6e41078365048d22296f1f8cf1ab8f65d34f848ae3ae483e44afc8a ]
dd if="$IMAGE" of="$BASE/BOOT" bs=4096 conv=fsync
sync
[ "$(head -c 38819856 "$BASE/BOOT" | sha256sum | cut -d ' ' -f 1)" = "$BOOT_HASH" ]
echo 'Complete Enforcing DSACK BOOT verified with patched init, apexd and policy30 retained'
