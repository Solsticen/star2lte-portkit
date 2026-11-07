#!/sbin/sh
set -eu
[ "$(getprop ro.boot.em.model)" = SM-G965F ]
mountpoint -q /system_root
P=/system_root/system
SRC=/data/local/tmp/portkit-pf-followup
sha() { sha256sum "$1" | cut -d ' ' -f 1; }
[ "$(sha "$P/etc/init/init.rilcommon.rc")" = 68c4a2bd79144d95ecb8a1a81cec76c005e7c49dae96aa8ebe7c760a16078af6 ]
[ "$(sha "$SRC/system__etc__init__init.rilcommon.rc")" = c5173ac114b213082d024b31ed338e0873c3056d5ae7e5b18e75665ca4a1499d ]
[ "$(sha "$P/etc/portkit/phonefarm-consumers.sh")" = be20a29add488f115f2023e9b093883ca35d6c9c542d20a1d3f89387868690ac ]
[ "$(sha "$SRC/system__etc__portkit__phonefarm-consumers.sh")" = 0788f5a7a9c1bec60e9d0888f846b402d086f2f03d8c1c8a4abb9bad70397329 ]
[ ! -e "$P/etc/init/portkit-phonefarm-appcheck.rc" ]
mount -o remount,rw /system_root
trap 'sync; mount -o remount,ro /system_root' EXIT
cp "$SRC/system__etc__init__init.rilcommon.rc" "$P/etc/init/init.rilcommon.rc"
chown 0:0 "$P/etc/init/init.rilcommon.rc"
chmod 0644 "$P/etc/init/init.rilcommon.rc"
chcon u:object_r:system_file:s0 "$P/etc/init/init.rilcommon.rc" || true
ls -lZ "$P/etc/init/init.rilcommon.rc" | grep -q u:object_r:system_file:s0
cp "$SRC/system__etc__portkit__phonefarm-consumers.sh" "$P/etc/portkit/phonefarm-consumers.sh"
chown 0:0 "$P/etc/portkit/phonefarm-consumers.sh"
chmod 0644 "$P/etc/portkit/phonefarm-consumers.sh"
chcon u:object_r:system_file:s0 "$P/etc/portkit/phonefarm-consumers.sh" || true
ls -lZ "$P/etc/portkit/phonefarm-consumers.sh" | grep -q u:object_r:system_file:s0
cp "$SRC/temporary-app-probe.rc" "$P/etc/init/portkit-phonefarm-appcheck.rc"
chown 0:0 "$P/etc/init/portkit-phonefarm-appcheck.rc"
chmod 0644 "$P/etc/init/portkit-phonefarm-appcheck.rc"
chcon u:object_r:system_file:s0 "$P/etc/init/portkit-phonefarm-appcheck.rc" || true
ls -lZ "$P/etc/init/portkit-phonefarm-appcheck.rc" | grep -q u:object_r:system_file:s0
echo PHONEFARM_PERSISTENT_AND_AT_GATES_INSTALLED
