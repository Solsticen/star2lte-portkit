#!/sbin/sh
set -eu
[ -x /sbin/twrp ]
[ "$(getprop ro.product.device)" = star2lte ]
mountpoint -q /system_root
DEST=/system_root/system/etc/init/hw/init.usb.rc
SAVE=/cache/portkit-adbd-domain-before.rc
INPUT=/cache/init.usb-adbd-domain.rc
[ ! -e "$SAVE" ]
[ "$(sha256sum "$DEST" | cut -d ' ' -f 1)" = acb7140714569f38446a1b4204bb992940c632fe7f1b0d5caf6e1ffe481827c9 ]
[ "$(sha256sum "$INPUT" | cut -d ' ' -f 1)" = 5103bb9f625b88e3a9d5efae57260378c58e8a70fd3f337815a82e82be4213d3 ]
cp -p "$DEST" "$SAVE"
mount -o remount,rw /system_root
cp "$INPUT" "$DEST"
chown 0:0 "$DEST"
chmod 0644 "$DEST"
chcon u:object_r:system_file:s0 "$DEST"
[ "$(sha256sum "$DEST" | cut -d ' ' -f 1)" = 5103bb9f625b88e3a9d5efae57260378c58e8a70fd3f337815a82e82be4213d3 ]
sync
mount -o remount,ro /system_root
echo PORTKIT_ADBD_DOMAIN_INSTALLED
