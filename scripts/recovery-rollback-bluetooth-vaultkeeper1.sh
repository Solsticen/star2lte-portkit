#!/sbin/sh
set -eu
[ -x /sbin/twrp ]
[ "$(getprop ro.boot.em.model)" = SM-G965F ]
LIB=/system_root/system/lib64/libbluetooth_jni.so
SAVE=/cache/portkit-bluetooth-vk1-before/libbluetooth_jni.so
[ "$(sha256sum "$LIB" | cut -d ' ' -f 1)" = 203f91d7652de90cc8de2b5c7746e347642655d05b4d5649fdb44f87e63f817d ]
[ "$(sha256sum "$SAVE" | cut -d ' ' -f 1)" = 97853261552fa6f637cccdfff979492d41bfa94bf9d296c79c772390011d6b01 ]
mount -o remount,rw /system_root
trap 'sync; mount -o remount,ro /system_root' EXIT
cp "$SAVE" "$LIB"
chown 0:0 "$LIB"
chmod 0644 "$LIB"
chcon -v u:object_r:system_lib_file:s0 "$LIB"
[ "$(sha256sum "$LIB" | cut -d ' ' -f 1)" = 97853261552fa6f637cccdfff979492d41bfa94bf9d296c79c772390011d6b01 ]
echo BLUETOOTH_METADATA_RESTORED
