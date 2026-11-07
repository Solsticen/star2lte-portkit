#!/sbin/sh
set -eu
[ -x /sbin/twrp ]
[ "$(getprop ro.boot.em.model)" = SM-G965F ]
mountpoint -q /system_root
SRC=/data/local/tmp/portkit-autoblocker-default
sha() { sha256sum "$1" | cut -d ' ' -f 1; }
put() {
 cp "$1" "$2.portkit-ab-next" || return 1
 chown 0:0 "$2.portkit-ab-next" || return 1
 chmod 0644 "$2.portkit-ab-next" || return 1
 chcon u:object_r:system_file:s0 "$2.portkit-ab-next" || true
 ls -lZ "$2.portkit-ab-next" | grep -q '[[:space:]]u:object_r:system_file:s0[[:space:]]' || return 1
 [ "$(sha "$1")" = "$(sha "$2.portkit-ab-next")" ] || return 1
 mv "$2.portkit-ab-next" "$2" || return 1
}
remove_trial() {
if [ -e "/system_root/system/etc/portkit/autoblocker-default-off.sh" ]; then [ "$(sha "/system_root/system/etc/portkit/autoblocker-default-off.sh")" = d89e77a30286cdbfb4e9cc6d4e3ceddf266e99ad3a0d77ca18ffee51dad2eb8e ] && rm "/system_root/system/etc/portkit/autoblocker-default-off.sh" || return 1; fi
if [ -e "/system_root/system/etc/init/portkit-autoblocker-defaults.rc" ]; then [ "$(sha "/system_root/system/etc/init/portkit-autoblocker-defaults.rc")" = 7e7eea649657399db44305e175b28df6679906f3c7bed53d1b764d67baff7321 ] && rm "/system_root/system/etc/init/portkit-autoblocker-defaults.rc" || return 1; fi
}
mount -o remount,rw /system_root
trap 'sync; mount -o remount,ro /system_root' EXIT
remove_trial
echo AUTOBLOCKER_DEFAULT_CODE_ROLLBACK_COMPLETE
