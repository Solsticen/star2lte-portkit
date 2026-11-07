#!/sbin/sh
set -eu
[ -x /sbin/twrp ]
[ "$(getprop ro.product.device)" = star2lte ]
mountpoint -q /system_root
mountpoint -q /vendor
SYS=/system_root/system
RC=/vendor/etc/init/android.hardware.audio.service.rc
mkdir -p /cache/portkit-boot-stderr-before
cp -p "$SYS/etc/init/portkit-boot-logcat.rc" /cache/portkit-boot-stderr-before/portkit-boot-logcat.rc
cp -p "$RC" /cache/portkit-boot-stderr-before/android.hardware.audio.service.rc
[ "$(grep -c '^service ' "$RC")" = 1 ]
grep -q '^service vendor.audio-hal /vendor/bin/hw/android.hardware.audio.service$' "$RC"
if ! grep -q '^[[:space:]]*stdio_to_kmsg' "$RC"; then
    printf '\n    stdio_to_kmsg\n' >> "$RC"
fi
cp /cache/portkit-boot-logcat.rc "$SYS/etc/init/portkit-boot-logcat.rc"
chown 0:0 "$SYS/etc/init/portkit-boot-logcat.rc"
chmod 0644 "$SYS/etc/init/portkit-boot-logcat.rc"
chcon -v u:object_r:system_file:s0 "$SYS/etc/init/portkit-boot-logcat.rc"
grep -A12 '^service vendor.audio-hal' "$RC"
cat "$SYS/etc/init/portkit-boot-logcat.rc"
sync
