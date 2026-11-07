#!/sbin/sh
set -eu
[ -x /sbin/twrp ]
[ "$(getprop ro.boot.em.model)" = SM-G965F ]
PROP=/system_root/system/build.prop
NEW=/cache/build-prop-core-oneui8.prop
SAVE=/cache/portkit-core-oneui-before
mountpoint -q /system_root
[ ! -e "$SAVE" ]
[ "$(sha256sum "$PROP" | cut -d ' ' -f 1)" = a9d5f01caa479e2916f920ba2f7ef21ecd02f9888082a2634916dc2e402216b8 ]
[ "$(grep -c '^ro.build.version.oneui=80000$' "$NEW")" = 1 ]
sed 's/^ro.build.version.oneui=80000$/ro.build.version.oneui=80500/' "$NEW" | cmp -s - "$PROP"
mkdir "$SAVE"
cp -p "$PROP" "$SAVE/build.prop"
mount -o remount,rw /system_root
trap 'sync; mount -o remount,ro /system_root' EXIT
cp "$NEW" "$PROP"
chown 0:0 "$PROP"
chmod 0644 "$PROP"
chcon u:object_r:system_file:s0 "$PROP"
cmp -s "$NEW" "$PROP"
echo S25_FE_CORE_ONEUI_VERSION_RESTORED
