#!/sbin/sh
set -eu
[ "$(getprop ro.boot.em.model)" = SM-G965F ]
mountpoint -q /vendor
S=/cache/portkit-km3-before
sha() { sha256sum "$1" | cut -d ' ' -f 1; }
[ "$(sha "$S/manifest.xml")" = 7c9e34ff42ca83c4f273e8094540354616fbb816c5443dbf1633fec5b01ed24f ]
[ "$(sha "$S/keymaster4.rc")" = 19e08c038d8fe2ad46f55429c6ee8022c8fc0d5c6f27ec5b672e18b797289e4a ]
[ "$(sha /vendor/etc/vintf/manifest.xml)" = 55a27df0aec07e4948dea22226b9f02dbd7f3defbec1911d1907c8cbde65ffb5 ]
[ "$(sha /vendor/etc/init/android.hardware.keymaster@4.0-service.rc)" = bcc2819ff403709d6319ddbb9f65f54849a855a6871b4dc9c5de7f02e6d8b963 ]
mount -o remount,rw /vendor
trap 'sync; mount -o remount,ro /vendor' EXIT
cp "$S/manifest.xml" /vendor/etc/vintf/manifest.xml
cp "$S/keymaster4.rc" /vendor/etc/init/android.hardware.keymaster@4.0-service.rc
chmod 0644 /vendor/etc/vintf/manifest.xml /vendor/etc/init/android.hardware.keymaster@4.0-service.rc
chcon u:object_r:vendor_configs_file:s0 /vendor/etc/vintf/manifest.xml /vendor/etc/init/android.hardware.keymaster@4.0-service.rc || true
echo KM4_DECLARATION_ROLLBACK_DONE
