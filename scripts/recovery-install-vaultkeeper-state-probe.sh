#!/sbin/sh
set -eu
[ -x /sbin/twrp ]
[ "$(getprop ro.product.device)" = star2lte ]
[ "$(getprop ro.boot.em.model)" = SM-G965F ]
mountpoint -q /system_root
SAVE=/cache/portkit-vk1-state-probe-before
JAR=/system_root/system/framework/services.jar
RC=/system_root/system/etc/init/portkit-usb-snapshot.rc
[ ! -e "$SAVE" ]
[ "$(sha256sum "$JAR" | cut -d ' ' -f 1)" = 4dacab1ab03dd19c1498f89de6180234f67ac56fa67d484db0249c94f0977b6f ]
[ "$(sha256sum /cache/services-vk1-state-probe.jar | cut -d ' ' -f 1)" = 76af6df5eec0a209d81e6387fbc4e334e40b6526a50a15ab0821accdec3c4c3c ]
[ "$(sha256sum "$RC" | cut -d ' ' -f 1)" = f3815450eb2784581f07d5135a92167e36660f385f2f32b3e5d0bd3e1bf883ad ]
mkdir "$SAVE"
cp -p "$JAR" "$SAVE/services.jar"
cp -p "$RC" "$SAVE/portkit-usb-snapshot.rc"
sed '/^# Automatically return after/,$d' "$RC" > "$SAVE/portkit-usb-snapshot-no-return.rc"
! grep -q sys.powerctl "$SAVE/portkit-usb-snapshot-no-return.rc"
mount -o remount,rw /system_root
trap 'sync; mount -o remount,ro /system_root' EXIT
cp /cache/services-vk1-state-probe.jar "$JAR"
cp "$SAVE/portkit-usb-snapshot-no-return.rc" "$RC"
chown 0:0 "$JAR" "$RC"
chmod 0644 "$JAR" "$RC"
chcon -v u:object_r:system_file:s0 "$JAR" "$RC"
[ "$(sha256sum "$JAR" | cut -d ' ' -f 1)" = 76af6df5eec0a209d81e6387fbc4e334e40b6526a50a15ab0821accdec3c4c3c ]
echo PORTKIT_READ_ONLY_VK_STATE_PROBE_INSTALLED_AUTO_RETURN_DISABLED
