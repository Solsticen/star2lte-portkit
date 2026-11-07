#!/sbin/sh
set -eu
[ -x /sbin/twrp ]
[ "$(getprop ro.boot.em.model)" = SM-G965F ]
mountpoint -q /system_root || mount -t ext4 -o ro /dev/block/platform/11120000.ufs/by-name/SYSTEM /system_root
XML=/system_root/system/etc/floating_feature.xml
NEW=/data/local/tmp/floating-feature-bixby-off.xml
SAVE=/cache/portkit-bixby-off-before
[ ! -e "$SAVE" ]
[ "$(sha256sum "$XML" | cut -d ' ' -f 1)" = 24a291f1f2048d2946babac2fe35a666ca5e99dfc7ece911622f8b2cd78790b0 ]
[ "$(sha256sum "$NEW" | cut -d ' ' -f 1)" = e86a89afc6dad130f45705b1a70c83d5e03194f56ad4196700b08041985985f1 ]
mkdir "$SAVE"
cp -p "$XML" "$SAVE/floating_feature.xml"
mount -o remount,rw /system_root
trap 'sync; mount -o remount,ro /system_root' EXIT
cp "$NEW" "$XML"
chown 0:0 "$XML"
chmod 0644 "$XML"
chcon u:object_r:system_file:s0 "$XML"
[ "$(sha256sum "$XML" | cut -d ' ' -f 1)" = e86a89afc6dad130f45705b1a70c83d5e03194f56ad4196700b08041985985f1 ]
echo BIXBY_DONOR_FEATURE_DISABLED_APP_DATA_RETAINED
