#!/sbin/sh
set -eu
[ -x /sbin/twrp ]
[ "$(getprop ro.product.device)" = star2lte ]
mountpoint -q /vendor
mountpoint -q /system_root
SAVE=/cache/portkit-vendor-adb-config-before
PROP=/vendor/build.prop
RC=/vendor/etc/init/init.recovery.samsungexynos9810.rc
INACTIVE=/vendor/etc/init/init.recovery.samsungexynos9810.rc.recovery-only
[ ! -e "$SAVE" ]
[ ! -e "$INACTIVE" ]
[ "$(sha256sum "$PROP" | cut -d ' ' -f 1)" = 7cf7c4ee2076b45a22a7f868e2cd7463540b965aa7ec2ccd6120fea9fdb01b89 ]
[ "$(sha256sum "$RC" | cut -d ' ' -f 1)" = 546adb39929fb40822e8ec26de32b122d5b6fc38cc7e23b0a8e3ff616d768762 ]
[ "$(sha256sum /cache/vendor-build-adb-shell.prop | cut -d ' ' -f 1)" = 62c4b191b224ffeed21b115b6bf6586bc5beed33231194ef3982d01621ce7861 ]
[ "$(sha256sum /system_root/system/build.prop | cut -d ' ' -f 1)" = a9d5f01caa479e2916f920ba2f7ef21ecd02f9888082a2634916dc2e402216b8 ]
mkdir "$SAVE"
cp -p "$PROP" "$SAVE/build.prop"
cp -p "$RC" "$SAVE/init.recovery.samsungexynos9810.rc"
cp -p /system_root/system/etc/init/portkit-usb-snapshot.rc "$SAVE/portkit-usb-snapshot.rc"
mount -o remount,rw /vendor
cp /cache/vendor-build-adb-shell.prop "$PROP"
chown 0:0 "$PROP"
chmod 0644 "$PROP"
chcon -v u:object_r:vendor_file:s0 "$PROP"
mv "$RC" "$INACTIVE"
[ "$(sha256sum "$PROP" | cut -d ' ' -f 1)" = 62c4b191b224ffeed21b115b6bf6586bc5beed33231194ef3982d01621ce7861 ]
[ "$(sha256sum "$INACTIVE" | cut -d ' ' -f 1)" = 546adb39929fb40822e8ec26de32b122d5b6fc38cc7e23b0a8e3ff616d768762 ]
mount -o remount,rw /system_root
cp /cache/portkit-usb-snapshot.rc /system_root/system/etc/init/portkit-usb-snapshot.rc
chown 0:0 /system_root/system/etc/init/portkit-usb-snapshot.rc
chmod 0644 /system_root/system/etc/init/portkit-usb-snapshot.rc
ls -lZ "$PROP" "$INACTIVE" /system_root/system/etc/init/portkit-usb-snapshot.rc
sync
mount -o remount,ro /system_root
mount -o remount,ro /vendor
echo PORTKIT_VENDOR_ADB_CONFIG_FIXED
