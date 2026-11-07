#!/sbin/sh
set -eu
[ "$(getprop ro.boot.em.model)" = SM-G965F ]
mountpoint -q /system_root
mountpoint -q /vendor
P=/system_root/system
SRC=/data/local/tmp/portkit-phonefarm-v3
SAVE=/cache/portkit-phonefarm-before
sha() { sha256sum "$1" | cut -d ' ' -f 1; }
[ "$(sha "$P/app/PhonefarmFrameworkOverlay/PhonefarmFrameworkOverlay.apk")" = bb2894824f776dd570b3381d41156749d9f4317e83821ccbab4db9cc8dcd0ece ]
[ ! -e /system_root/product/overlay/PhonefarmFrameworkOverlay.apk ]
[ "$(sha "$P/priv-app/TasManager/TasManager.apk")" = 2174bf39e7b5385ad3c46d424a41e356208a582303ac8d18aaa6a38452cc4bf6 ]
[ "$(sha "$SRC/system__etc__portkit__phonefarm-consumers.sh")" = be20a29add488f115f2023e9b093883ca35d6c9c542d20a1d3f89387868690ac ]
[ "$(sha "$SRC/product__overlay__PhonefarmFrameworkOverlay.apk")" = af99c087ed40d91cd4518d40c6a8583f3f022b933aa9533b17a17deaebd3bead ]
[ "$(sha "$SRC/vendor__etc__init__emservice.rc")" = d15a6e6cbf88ab782f641586311aafc890851da6dcc43892fe5b4d1d4f67cfa7 ]
[ "$(sha "/vendor/etc/init/emservice.rc")" = 82f3f984bb5db1ed1d33ffd294e41dd906bb1909f1647d9434197917b7f55224 ]
[ -e "$SAVE/vendor__etc__init__emservice.rc" ] || cp "/vendor/etc/init/emservice.rc" "$SAVE/vendor__etc__init__emservice.rc"
[ "$(sha "$SRC/vendor__etc__init__init.vendor.rilcommon.rc")" = d15a6e6cbf88ab782f641586311aafc890851da6dcc43892fe5b4d1d4f67cfa7 ]
[ "$(sha "/vendor/etc/init/init.vendor.rilcommon.rc")" = 43c614b37526e95b69e1a584c6aabb526aa123151cdd3edadda4196fd0eab1f2 ]
[ -e "$SAVE/vendor__etc__init__init.vendor.rilcommon.rc" ] || cp "/vendor/etc/init/init.vendor.rilcommon.rc" "$SAVE/vendor__etc__init__init.vendor.rilcommon.rc"
cp "$P/priv-app/TasManager/TasManager.apk" "$SAVE/TasManager.apk"
[ "$(sha "$SAVE/TasManager.apk")" = 2174bf39e7b5385ad3c46d424a41e356208a582303ac8d18aaa6a38452cc4bf6 ]
mount -o remount,rw /system_root
mount -o remount,rw /vendor
trap 'sync; mount -o remount,ro /system_root; mount -o remount,ro /vendor' EXIT
cp "$SRC/system__etc__portkit__phonefarm-consumers.sh" "/system_root/system/etc/portkit/phonefarm-consumers.sh"
chown 0:0 "/system_root/system/etc/portkit/phonefarm-consumers.sh"
chmod 0644 "/system_root/system/etc/portkit/phonefarm-consumers.sh"
chcon u:object_r:system_file:s0 "/system_root/system/etc/portkit/phonefarm-consumers.sh" || true
ls -lZ "/system_root/system/etc/portkit/phonefarm-consumers.sh" | grep -q u:object_r:system_file:s0
[ "$(sha "/system_root/system/etc/portkit/phonefarm-consumers.sh")" = be20a29add488f115f2023e9b093883ca35d6c9c542d20a1d3f89387868690ac ]
cp "$SRC/product__overlay__PhonefarmFrameworkOverlay.apk" "/system_root/product/overlay/PhonefarmFrameworkOverlay.apk"
chown 0:0 "/system_root/product/overlay/PhonefarmFrameworkOverlay.apk"
chmod 0644 "/system_root/product/overlay/PhonefarmFrameworkOverlay.apk"
chcon u:object_r:system_file:s0 "/system_root/product/overlay/PhonefarmFrameworkOverlay.apk" || true
ls -lZ "/system_root/product/overlay/PhonefarmFrameworkOverlay.apk" | grep -q u:object_r:system_file:s0
[ "$(sha "/system_root/product/overlay/PhonefarmFrameworkOverlay.apk")" = af99c087ed40d91cd4518d40c6a8583f3f022b933aa9533b17a17deaebd3bead ]
cp "$SRC/vendor__etc__init__emservice.rc" "/vendor/etc/init/emservice.rc"
chown 0:0 "/vendor/etc/init/emservice.rc"
chmod 0644 "/vendor/etc/init/emservice.rc"
chcon u:object_r:vendor_configs_file:s0 "/vendor/etc/init/emservice.rc" || true
ls -lZ "/vendor/etc/init/emservice.rc" | grep -q u:object_r:vendor_configs_file:s0
[ "$(sha "/vendor/etc/init/emservice.rc")" = d15a6e6cbf88ab782f641586311aafc890851da6dcc43892fe5b4d1d4f67cfa7 ]
cp "$SRC/vendor__etc__init__init.vendor.rilcommon.rc" "/vendor/etc/init/init.vendor.rilcommon.rc"
chown 0:0 "/vendor/etc/init/init.vendor.rilcommon.rc"
chmod 0644 "/vendor/etc/init/init.vendor.rilcommon.rc"
chcon u:object_r:vendor_configs_file:s0 "/vendor/etc/init/init.vendor.rilcommon.rc" || true
ls -lZ "/vendor/etc/init/init.vendor.rilcommon.rc" | grep -q u:object_r:vendor_configs_file:s0
[ "$(sha "/vendor/etc/init/init.vendor.rilcommon.rc")" = d15a6e6cbf88ab782f641586311aafc890851da6dcc43892fe5b4d1d4f67cfa7 ]
rm "$P/app/PhonefarmFrameworkOverlay/PhonefarmFrameworkOverlay.apk"
rm "$P/priv-app/TasManager/TasManager.apk"
echo PHONEFARM_V3_INSTALLED
