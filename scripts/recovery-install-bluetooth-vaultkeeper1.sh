#!/sbin/sh
set -eu
[ -x /sbin/twrp ]
[ "$(getprop ro.boot.em.model)" = SM-G965F ]
JAR=/system_root/system/lib64/libbluetooth_jni.so
NEW=/cache/libbluetooth_jni-vaultkeeper1.so
SAVE=/cache/portkit-bluetooth-vk1-before
mountpoint -q /system_root || mount -t ext4 -o ro /dev/block/platform/11120000.ufs/by-name/SYSTEM /system_root
mountpoint -q /vendor || mount -t ext4 -o ro /dev/block/platform/11120000.ufs/by-name/VENDOR /vendor
if [ -e "$SAVE" ]; then
    [ "$(sha256sum "$SAVE/libbluetooth_jni.so" | cut -d ' ' -f 1)" = 97853261552fa6f637cccdfff979492d41bfa94bf9d296c79c772390011d6b01 ]
else
    mkdir "$SAVE"
    cp -p "$JAR" "$SAVE/libbluetooth_jni.so"
fi
[ "$(sha256sum "$JAR" | cut -d ' ' -f 1)" = 97853261552fa6f637cccdfff979492d41bfa94bf9d296c79c772390011d6b01 ]
[ "$(sha256sum "$NEW" | cut -d ' ' -f 1)" = 203f91d7652de90cc8de2b5c7746e347642655d05b4d5649fdb44f87e63f817d ]
[ "$(sha256sum /system_root/system/lib64/hw/vaultkeeper1/libvkmanager_s9.so | cut -d ' ' -f 1)" = b5f33151916f1ab27d6bf91cf215c35ed76360df92de4cec2c525b282829a9cf ]


mount -o remount,rw /system_root
trap 'sync; mount -o remount,ro /system_root' EXIT
cp "$NEW" "$JAR"
chown 0:0 "$JAR"
chmod 0644 "$JAR"
chcon -v u:object_r:system_lib_file:s0 "$JAR"
[ "$(sha256sum "$JAR" | cut -d ' ' -f 1)" = 203f91d7652de90cc8de2b5c7746e347642655d05b4d5649fdb44f87e63f817d ]
echo BLUETOOTH_VAULTKEEPER1_METADATA_TRIAL_INSTALLED
