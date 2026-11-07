#!/sbin/sh
set -eu
[ -x /sbin/twrp ]
[ "$(getprop ro.product.device)" = star2lte ]
mountpoint -q /vendor
mountpoint -q /system_root
SAVE=/cache/portkit-adb-source-scope-before
OLD_RC=/vendor/etc/init/init.recovery.samsungexynos9810.rc.recovery-only
NEW_RC=/vendor/etc/portkit/recovery-init/init.recovery.samsungexynos9810.rc
[ ! -e "$SAVE" ]
[ ! -e "$NEW_RC" ]
[ "$(sha256sum "$OLD_RC" | cut -d ' ' -f 1)" = 546adb39929fb40822e8ec26de32b122d5b6fc38cc7e23b0a8e3ff616d768762 ]
[ "$(sha256sum /vendor/odm_dlkm/etc/build.prop | cut -d ' ' -f 1)" = 9062bcc7be5c85df25675435059888231773bdae3dece3c631ac2ae4d62daba0 ]
[ "$(sha256sum /vendor/vendor_dlkm/etc/build.prop | cut -d ' ' -f 1)" = dc786ce8d7aaf73742389cf179b222292270b118204bed08b0b53a2fc23a4ae9 ]
[ "$(sha256sum /cache/odm-dlkm-build-adb-shell.prop | cut -d ' ' -f 1)" = f539ffec8a9782ede4d441afe27d28ed490005c884b59bdd8f1db35cbac088fc ]
[ "$(sha256sum /cache/vendor-dlkm-build-adb-shell.prop | cut -d ' ' -f 1)" = ea8406928486d0b0628f808e885210bd072b3f8a46db553425431ca47e8d9092 ]
mkdir "$SAVE"
cp -p "$OLD_RC" "$SAVE/init.recovery.samsungexynos9810.rc"
cp -p /vendor/odm_dlkm/etc/build.prop "$SAVE/odm-dlkm.prop"
cp -p /vendor/vendor_dlkm/etc/build.prop "$SAVE/vendor-dlkm.prop"
cp -p /system_root/system/etc/init/portkit-usb-snapshot.rc "$SAVE/portkit-usb-snapshot.rc"
mount -o remount,rw /vendor
mkdir -p /vendor/etc/portkit/recovery-init
mv "$OLD_RC" "$NEW_RC"
cp /cache/odm-dlkm-build-adb-shell.prop /vendor/odm_dlkm/etc/build.prop
cp /cache/vendor-dlkm-build-adb-shell.prop /vendor/vendor_dlkm/etc/build.prop
chown 0:0 /vendor/odm_dlkm/etc/build.prop /vendor/vendor_dlkm/etc/build.prop
chmod 0644 /vendor/odm_dlkm/etc/build.prop /vendor/vendor_dlkm/etc/build.prop
chcon -v u:object_r:vendor_file:s0 /vendor/odm_dlkm/etc/build.prop /vendor/vendor_dlkm/etc/build.prop
mount -o remount,rw /system_root
cp /cache/portkit-usb-snapshot.rc /system_root/system/etc/init/portkit-usb-snapshot.rc
sync
mount -o remount,ro /system_root
mount -o remount,ro /vendor
sha256sum /vendor/odm_dlkm/etc/build.prop /vendor/vendor_dlkm/etc/build.prop "$NEW_RC"
echo PORTKIT_ADB_SOURCE_SCOPE_FIXED
