#!/sbin/sh
set -eu
[ "$(getprop ro.boot.em.model)" = SM-G965F ]
mountpoint -q /system_root
P=/system_root/system
[ "$(sha256sum "$P/overlay/PhonefarmFrameworkOverlay.apk" | cut -d ' ' -f 1)" = bb2894824f776dd570b3381d41156749d9f4317e83821ccbab4db9cc8dcd0ece ]
[ "$(sha256sum "$P/etc/permissions/portkit-phonefarm-unsupported.xml" | cut -d ' ' -f 1)" = cbc69479b30170f0d222efc4fbaca7665e586568b42ca123e76866047eea6bc7 ]
[ ! -e "$P/app/PhonefarmFrameworkOverlay/PhonefarmFrameworkOverlay.apk" ]
[ "$(ls -A "$P/app/PhonefarmFrameworkOverlay" 2>/dev/null | wc -l)" = 0 ]
mount -o remount,rw /system_root
trap 'sync; mount -o remount,ro /system_root' EXIT
mkdir -p "$P/app/PhonefarmFrameworkOverlay"
chmod 0755 "$P/app/PhonefarmFrameworkOverlay" "$P/overlay"
chown 0:0 "$P/app/PhonefarmFrameworkOverlay"
chcon u:object_r:system_file:s0 "$P/app/PhonefarmFrameworkOverlay" || true
ls -ldZ "$P/app/PhonefarmFrameworkOverlay" | grep -q u:object_r:system_file:s0
cp "$P/overlay/PhonefarmFrameworkOverlay.apk" "$P/app/PhonefarmFrameworkOverlay/PhonefarmFrameworkOverlay.apk"
chmod 0644 "$P/app/PhonefarmFrameworkOverlay/PhonefarmFrameworkOverlay.apk"
chcon u:object_r:system_file:s0 "$P/app/PhonefarmFrameworkOverlay/PhonefarmFrameworkOverlay.apk" || true
ls -ldZ "$P/app/PhonefarmFrameworkOverlay/PhonefarmFrameworkOverlay.apk" | grep -q u:object_r:system_file:s0
[ "$(sha256sum "$P/app/PhonefarmFrameworkOverlay/PhonefarmFrameworkOverlay.apk" | cut -d ' ' -f 1)" = bb2894824f776dd570b3381d41156749d9f4317e83821ccbab4db9cc8dcd0ece ]
rm "$P/overlay/PhonefarmFrameworkOverlay.apk"
cp /data/local/tmp/portkit-pf-unsupported-v2.xml "$P/etc/permissions/portkit-phonefarm-unsupported.xml"
chmod 0644 "$P/etc/permissions/portkit-phonefarm-unsupported.xml"
chcon u:object_r:system_file:s0 "$P/etc/permissions/portkit-phonefarm-unsupported.xml" || true
ls -ldZ "$P/etc/permissions/portkit-phonefarm-unsupported.xml" | grep -q u:object_r:system_file:s0
echo PHONEFARM_OVERLAY_RELOCATED
