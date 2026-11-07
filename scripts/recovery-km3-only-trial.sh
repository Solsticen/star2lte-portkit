#!/sbin/sh
set -eu
[ "$(getprop ro.boot.em.model)" = SM-G965F ]
mountpoint -q /vendor
S=/data/local/tmp/portkit-km3-trial
SAVE=/cache/portkit-km3-before
sha() { sha256sum "$1" | cut -d ' ' -f 1; }
[ "$(sha /vendor/etc/vintf/manifest.xml)" = 7c9e34ff42ca83c4f273e8094540354616fbb816c5443dbf1633fec5b01ed24f ]
[ "$(sha /vendor/etc/init/android.hardware.keymaster@4.0-service.rc)" = 19e08c038d8fe2ad46f55429c6ee8022c8fc0d5c6f27ec5b672e18b797289e4a ]
[ "$(sha "$S/manifest-km3.xml")" = 55a27df0aec07e4948dea22226b9f02dbd7f3defbec1911d1907c8cbde65ffb5 ]
[ "$(sha "$S/keymaster4-disabled.rc")" = bcc2819ff403709d6319ddbb9f65f54849a855a6871b4dc9c5de7f02e6d8b963 ]
mkdir -p "$SAVE"; chmod 0700 "$SAVE"
[ -e "$SAVE/manifest.xml" ] || cp /vendor/etc/vintf/manifest.xml "$SAVE/manifest.xml"
[ -e "$SAVE/keymaster4.rc" ] || cp /vendor/etc/init/android.hardware.keymaster@4.0-service.rc "$SAVE/keymaster4.rc"
[ "$(sha "$SAVE/manifest.xml")" = 7c9e34ff42ca83c4f273e8094540354616fbb816c5443dbf1633fec5b01ed24f ]
[ "$(sha "$SAVE/keymaster4.rc")" = 19e08c038d8fe2ad46f55429c6ee8022c8fc0d5c6f27ec5b672e18b797289e4a ]
mount -o remount,rw /vendor
trap 'sync; mount -o remount,ro /vendor' EXIT
put() {
 cp "$1" "$2"; chown 0:0 "$2"; chmod 0644 "$2"
 chcon u:object_r:vendor_configs_file:s0 "$2" || true
 ls -lZ "$2" | grep -q u:object_r:vendor_configs_file:s0
 [ "$(sha "$1")" = "$(sha "$2")" ]
}
put "$S/manifest-km3.xml" /vendor/etc/vintf/manifest.xml
put "$S/keymaster4-disabled.rc" /vendor/etc/init/android.hardware.keymaster@4.0-service.rc
echo GENUINE_KM3_ONLY_TRIAL_INSTALLED
