#!/sbin/sh
set -eu
[ -x /sbin/twrp ]
[ "$(getprop ro.product.device)" = star2lte ]
mountpoint -q /system_root
[ ! -e /system_root/system/bin/portkit-usb-snapshot-wrapper ]
[ ! -e /system_root/system/etc/portkit-usb-snapshot.sh ]
[ ! -e /system_root/system/etc/init/portkit-usb-snapshot.rc ]
[ "$(sha256sum /cache/portkit-usb-snapshot-wrapper | cut -d ' ' -f 1)" = 9c94f21c2252ea6f234e8b34573340c96c46bbdc7ce53e4da173d3189f85bc58 ]
mount -o remount,rw /system_root
cp /cache/portkit-usb-snapshot-wrapper /system_root/system/bin/portkit-usb-snapshot-wrapper
cp /cache/portkit-usb-snapshot.sh /system_root/system/etc/portkit-usb-snapshot.sh
cp /cache/portkit-usb-snapshot.rc /system_root/system/etc/init/portkit-usb-snapshot.rc
chown 0:2000 /system_root/system/bin/portkit-usb-snapshot-wrapper
chmod 0755 /system_root/system/bin/portkit-usb-snapshot-wrapper
chcon -v u:object_r:shell_exec:s0 /system_root/system/bin/portkit-usb-snapshot-wrapper
chown 0:0 /system_root/system/etc/portkit-usb-snapshot.sh /system_root/system/etc/init/portkit-usb-snapshot.rc
chmod 0644 /system_root/system/etc/portkit-usb-snapshot.sh /system_root/system/etc/init/portkit-usb-snapshot.rc
chcon -v u:object_r:system_file:s0 /system_root/system/etc/portkit-usb-snapshot.sh /system_root/system/etc/init/portkit-usb-snapshot.rc
sync
mount -o remount,ro /system_root
ls -lZ /system_root/system/bin/portkit-usb-snapshot-wrapper /system_root/system/etc/portkit-usb-snapshot.sh /system_root/system/etc/init/portkit-usb-snapshot.rc
echo PORTKIT_USB_SNAPSHOT_INSTALLED
