#!/sbin/sh
set -eu
BASE=/dev/block/platform/11120000.ufs/by-name
IMAGE=/sdcard/UN1CA-complete-dsack-enforcing-boot.img
BOOT_HASH=fa76fdecebc547ae3bc6c9713fd8220114cca10f4ec6c3a98aa10741fae4e72b
INIT_HASH=c16260b86d386b2cb7313fb014e575fa96e1c63de7fe7884fdcecaffda6d2b21
VENDOR_HASH=e88193da6b16dc55a4a2e4e10d2cfb61ba42a27686a53018891b3ac7bddec94a
SYS=/mnt/portkit-finish-system
VENDOR=/mnt/portkit-finish-vendor
[ "$(getprop ro.product.device)" = star2lte ]
[ "$(blockdev --getsize64 "$BASE/BOOT")" = 57671680 ]
[ "$(wc -c < "$IMAGE")" = 38819856 ]
[ "$(sha256sum "$IMAGE" | cut -d ' ' -f 1)" = "$BOOT_HASH" ]
mkdir -p "$SYS" "$VENDOR"
mount -t ext4 -o ro "$BASE/VENDOR" "$VENDOR"
[ "$(tr -d '\r\n' < "$VENDOR/etc/selinux/plat_sepolicy_vers.txt")" = 33.0 ]
[ "$(sha256sum "$VENDOR/etc/selinux/vendor_sepolicy.cil" | cut -d ' ' -f 1)" = "$VENDOR_HASH" ]
umount "$VENDOR"
mount -t ext4 -o rw "$BASE/SYSTEM" "$SYS"
[ "$(sha256sum "$SYS/system/bin/init" | cut -d ' ' -f 1)" = "$INIT_HASH" ]
chown 0:2000 "$SYS/system/bin/init"
chmod 0750 "$SYS/system/bin/init"
chcon u:object_r:init_exec:s0 "$SYS/system/bin/init"
ls -lZ "$SYS/system/bin/init"
sync
umount "$SYS"
BACKUP=/sdcard/portkit-stockdiag-before-complete.img
if [ ! -f "$BACKUP" ]; then
    dd if="$BASE/BOOT" of="$BACKUP" bs=1048576
    sync
fi
[ "$(wc -c < "$BACKUP")" = 57671680 ]
dd if="$IMAGE" of="$BASE/BOOT" bs=4096 conv=fsync
sync
actual=$(head -c 38819856 "$BASE/BOOT" | sha256sum | cut -d ' ' -f 1)
[ "$actual" = "$BOOT_HASH" ]
echo "BOOT readback: $actual"
echo 'Matching vendor33, corrected init label and complete enforcing BOOT verified'
