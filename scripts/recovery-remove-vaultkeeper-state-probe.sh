#!/sbin/sh
set -eu
[ -x /sbin/twrp ]
[ "$(getprop ro.boot.em.model)" = SM-G965F ]
JAR=/system_root/system/framework/services.jar
SAVE=/cache/portkit-vk1-state-probe-before/services.jar
[ "$(sha256sum "$JAR" | cut -d ' ' -f 1)" = 76af6df5eec0a209d81e6387fbc4e334e40b6526a50a15ab0821accdec3c4c3c ]
[ "$(sha256sum "$SAVE" | cut -d ' ' -f 1)" = 4dacab1ab03dd19c1498f89de6180234f67ac56fa67d484db0249c94f0977b6f ]
! grep -q sys.powerctl /system_root/system/etc/init/portkit-usb-snapshot.rc
mount -o remount,rw /system_root
trap 'sync; mount -o remount,ro /system_root' EXIT
cp "$SAVE" "$JAR"
chown 0:0 "$JAR"
chmod 0644 "$JAR"
chcon -v u:object_r:system_file:s0 "$JAR"
[ "$(sha256sum "$JAR" | cut -d ' ' -f 1)" = 4dacab1ab03dd19c1498f89de6180234f67ac56fa67d484db0249c94f0977b6f ]
echo VK_PROBE_REMOVED_AUTO_RETURN_STAYS_DISABLED
