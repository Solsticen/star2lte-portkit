#!/sbin/sh
set -eu
[ "$(getprop ro.boot.em.model)" = SM-G965F ]
mountpoint -q /system_root
mountpoint -q /vendor
S=/data/local/tmp/portkit-last-consumers
SAVE=/cache/portkit-phonefarm-before
sha() { sha256sum "$1" | cut -d ' ' -f 1; }
[ "$(sha "/system_root/system/framework/services.jar")" = 6fe303fdf368cbb9a1f307863c037338da5a7ee12bc4a31b4905cba1116aa6e4 ]
[ "$(sha "$S/system__framework__services.jar")" = 6fcacece3859df2e6aff0d2f706d7c1d1f1968f12db85fa3e89cd13bd8c00e90 ]
[ "$(sha "/vendor/etc/hyper/config_vendor.json")" = 4109ea529102dab0969b0949bbe45fd19ffe9ca4f113da1736cbdda14dae5799 ]
[ "$(sha "$S/vendor__etc__hyper__config_vendor.json")" = 18e2f404cc0de9e11a1c5ac0862dc199a56ee434d241ef9d3193f56432f65a6b ]
[ -e "$SAVE/vendor__etc__hyper__config_vendor.json" ] || cp /vendor/etc/hyper/config_vendor.json "$SAVE/vendor__etc__hyper__config_vendor.json"
[ ! -e /data/local/tmp/portkit-phonefarm-soak-km3-15m ]
[ ! -L /data/local/tmp/portkit-phonefarm-soak ]
echo CAPTURE_15MIN_STOPPED_FOR_FINAL_CONSUMER_GATES > /data/local/tmp/portkit-phonefarm-soak/status.txt
mv /data/local/tmp/portkit-phonefarm-soak /data/local/tmp/portkit-phonefarm-soak-km3-15m
mount -o remount,rw /system_root
mount -o remount,rw /vendor
trap 'sync; mount -o remount,ro /system_root; mount -o remount,ro /vendor' EXIT
cp "$S/system__framework__services.jar" "/system_root/system/framework/services.jar"
chown 0:0 "/system_root/system/framework/services.jar"
chmod 0644 "/system_root/system/framework/services.jar"
chcon u:object_r:system_file:s0 "/system_root/system/framework/services.jar" || true
ls -lZ "/system_root/system/framework/services.jar" | grep -q u:object_r:system_file:s0
[ "$(sha "/system_root/system/framework/services.jar")" = 6fcacece3859df2e6aff0d2f706d7c1d1f1968f12db85fa3e89cd13bd8c00e90 ]
cp "$S/vendor__etc__hyper__config_vendor.json" "/vendor/etc/hyper/config_vendor.json"
chown 0:0 "/vendor/etc/hyper/config_vendor.json"
chmod 0644 "/vendor/etc/hyper/config_vendor.json"
chcon u:object_r:vendor_configs_file:s0 "/vendor/etc/hyper/config_vendor.json" || true
ls -lZ "/vendor/etc/hyper/config_vendor.json" | grep -q u:object_r:vendor_configs_file:s0
[ "$(sha "/vendor/etc/hyper/config_vendor.json")" = 18e2f404cc0de9e11a1c5ac0862dc199a56ee434d241ef9d3193f56432f65a6b ]
echo LAST_CONSUMER_GATES_INSTALLED
