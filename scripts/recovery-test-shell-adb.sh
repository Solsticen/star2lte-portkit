#!/sbin/sh
set -eu
[ -x /sbin/twrp ]
[ "$(getprop ro.product.device)" = star2lte ]
mountpoint -q /system_root
PROP=/system_root/system/build.prop
RC=/system_root/system/etc/init/hw/init.usb.rc
SAVE=/cache/portkit-shell-adb-before
[ ! -e "$SAVE" ]
[ "$(sha256sum "$PROP" | cut -d ' ' -f 1)" = 4d0e253197706818a26da6330b5d56b512762e45110d0fc57491db1a31251abf ]
[ "$(sha256sum "$RC" | cut -d ' ' -f 1)" = 5103bb9f625b88e3a9d5efae57260378c58e8a70fd3f337815a82e82be4213d3 ]
[ "$(sha256sum /cache/portkit-adbd-domain-before.rc | cut -d ' ' -f 1)" = acb7140714569f38446a1b4204bb992940c632fe7f1b0d5caf6e1ffe481827c9 ]
[ "$(sha256sum /cache/build.prop-shell-adb | cut -d ' ' -f 1)" = a9d5f01caa479e2916f920ba2f7ef21ecd02f9888082a2634916dc2e402216b8 ]
mkdir "$SAVE"
cp -p "$PROP" "$SAVE/build.prop"
cp -p "$RC" "$SAVE/init.usb.rc"
mount -o remount,rw /system_root
cp /cache/build.prop-shell-adb "$PROP"
cp /cache/portkit-adbd-domain-before.rc "$RC"
chown 0:0 "$PROP" "$RC"
chmod 0644 "$PROP" "$RC"
# Overwriting existing files preserves their verified system_file labels.
ls -lZ "$PROP" "$RC"
[ "$(sha256sum "$PROP" | cut -d ' ' -f 1)" = a9d5f01caa479e2916f920ba2f7ef21ecd02f9888082a2634916dc2e402216b8 ]
[ "$(sha256sum "$RC" | cut -d ' ' -f 1)" = acb7140714569f38446a1b4204bb992940c632fe7f1b0d5caf6e1ffe481827c9 ]
sync
mount -o remount,ro /system_root
echo PORTKIT_SHELL_ADB_TRIAL_READY
