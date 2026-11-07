#!/sbin/sh
set -u
[ "$(getprop ro.boot.em.model)" = SM-G965N ] || exit 1
chmod 755 /tmp/portkit-legacy-native-updater
echo RUNNING >/tmp/portkit-native-install.status
/tmp/portkit-legacy-native-updater 3 1 /data/media/0/PortKit_OneUI8_Android16_G965N_v4-fresh-sign.zip >/tmp/portkit-native-install.log 2>&1
rc=$?
echo "$rc" >/tmp/portkit-native-install.exit
echo "NATIVE_UPDATER_EXIT=$rc" >/tmp/portkit-native-install.status
tail -45 /tmp/portkit-native-install.log
exit "$rc"
