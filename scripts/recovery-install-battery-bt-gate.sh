#!/sbin/sh
set -eu
[ "$(getprop ro.boot.em.model)" = SM-G965F ]
mountpoint -q /system_root
P=/system_root/system/framework/services.jar
S=/data/local/tmp/portkit-battery-bt-final/services.jar
sha() { sha256sum "$1" | cut -d ' ' -f 1; }
[ "$(sha "$P")" = 6fcacece3859df2e6aff0d2f706d7c1d1f1968f12db85fa3e89cd13bd8c00e90 ]
[ "$(sha "$S")" = dc4ae1a9fad2952502d864a4b34b162e62b8404c87bf9b04de91a97c8f6c3d4f ]
[ ! -e /data/local/tmp/portkit-phonefarm-soak-mars-only ]
[ ! -L /data/local/tmp/portkit-phonefarm-soak ]
echo INCOMPLETE_FOR_BATTERY_BT_GATE > /data/local/tmp/portkit-phonefarm-soak/status.txt
mv /data/local/tmp/portkit-phonefarm-soak /data/local/tmp/portkit-phonefarm-soak-mars-only
mount -o remount,rw /system_root
trap 'sync; mount -o remount,ro /system_root' EXIT
cp "$S" "$P.portkit-next"; chown 0:0 "$P.portkit-next"; chmod 0644 "$P.portkit-next"
chcon u:object_r:system_file:s0 "$P.portkit-next" || true
ls -lZ "$P.portkit-next" | grep -q u:object_r:system_file:s0
[ "$(sha "$P.portkit-next")" = dc4ae1a9fad2952502d864a4b34b162e62b8404c87bf9b04de91a97c8f6c3d4f ]
mv "$P.portkit-next" "$P"
echo BATTERY_BT_CONSUMER_GATE_INSTALLED
