#!/sbin/sh
set -eu
[ -x /sbin/twrp ]
[ "$(getprop ro.boot.em.model)" = SM-G965F ]
XML=/system_root/system/etc/floating_feature.xml
NEW=/cache/floating-feature-siop-default.xml
SAVE=/cache/portkit-siop-before
mountpoint -q /system_root
[ ! -e "$SAVE" ]
[ "$(sha256sum "$XML" | cut -d ' ' -f 1)" = 4a0d0a25e67fc108934b87c01d9c99e5ab6df2530af4c9509440c5d455abdf0d ]
[ "$(sha256sum "$NEW" | cut -d ' ' -f 1)" = 24a291f1f2048d2946babac2fe35a666ca5e99dfc7ece911622f8b2cd78790b0 ]
mkdir "$SAVE"
cp -p "$XML" "$SAVE/floating_feature.xml"
mount -o remount,rw /system_root
trap 'sync; mount -o remount,ro /system_root' EXIT
cp "$NEW" "$XML"
chown 0:0 "$XML"
chmod 0644 "$XML"
chcon -v u:object_r:system_file:s0 "$XML"
[ "$(sha256sum "$XML" | cut -d ' ' -f 1)" = 24a291f1f2048d2946babac2fe35a666ca5e99dfc7ece911622f8b2cd78790b0 ]
echo GENUINE_GENERIC_SIOP_PROFILE_SELECTED_NO_APK_CHANGES
