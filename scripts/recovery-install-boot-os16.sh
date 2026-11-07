#!/sbin/sh
set -eu
[ -x /sbin/twrp ]
[ "$(getprop ro.product.device)" = star2lte ]
BOOT=/dev/block/platform/11120000.ufs/by-name/BOOT
IMAGE=/sdcard/UN1CA-diag2-os16-202608.img
BACKUP=/sdcard/portkit-before-boot-osversion.img
[ "$(blockdev --getsize64 "$BOOT")" = 57671680 ]
[ "$(sha256sum "$BACKUP" | cut -d ' ' -f 1)" = 381f3395bff1d74810754d34b5c50b9f35382ee55815f5a435c1cb6e520bced2 ]
[ "$(sha256sum "$BOOT" | cut -d ' ' -f 1)" = 381f3395bff1d74810754d34b5c50b9f35382ee55815f5a435c1cb6e520bced2 ]
[ "$(wc -c < "$IMAGE")" = 38973456 ]
[ "$(sha256sum "$IMAGE" | cut -d ' ' -f 1)" = a48e442a33063051adb3cd84b1eeff89b68f65f96415033b2a6b01ef8494b633 ]
mountpoint -q /system_root
PROP=/system_root/system/build.prop
[ "$(sha256sum "$PROP" | cut -d ' ' -f 1)" = 41456bf1a760554477cb6d68e42f9b552ef9a78ff89c0a7d54a18c0423685405 ]
# Restore the userdebug trial so this boot tests only BOOT metadata correction.
OLDPROP=/cache/portkit-build-prop-before-keymaster-userdebug
[ "$(sha256sum "$OLDPROP" | cut -d ' ' -f 1)" = 4d0e253197706818a26da6330b5d56b512762e45110d0fc57491db1a31251abf ]
cp "$OLDPROP" "$PROP"
chown 0:0 "$PROP"
chmod 0644 "$PROP"
chcon -v u:object_r:system_file:s0 "$PROP"
[ "$(sha256sum "$PROP" | cut -d ' ' -f 1)" = 4d0e253197706818a26da6330b5d56b512762e45110d0fc57491db1a31251abf ]
dd if="$IMAGE" of="$BOOT" bs=4096 conv=fsync
sync
[ "$(sha256sum "$BOOT" | cut -d ' ' -f 1)" = 421a6682e7e6327d960eff26914483f5d45fa475d98c2e6da3695e3e290b18d3 ]
echo BOOT_OS16_METADATA_VERIFIED
