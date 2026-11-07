#!/sbin/sh
set -eu
[ "$(getprop ro.boot.em.model)" = SM-G965F ]
mountpoint -q /system_root
P=/system_root/system
sha() { sha256sum "$1" | cut -d ' ' -f 1; }
[ "$(sha "$P/etc/init/portkit-phonefarm-soak.rc")" = ea5092ae0ccb4b63335aaef4d02d21d060fc5675c1fb0775e0cfabf4688520e2 ]
[ "$(sha "$P/etc/init/portkit-phonefarm-appcheck.rc")" = 7dcf5cffb194717dfeea424d46b121ffacd09248432122fd21d5f27e388fcf5a ]
[ "$(sha "$P/etc/portkit/phonefarm-consistency-soak.sh")" = 3a57c804e970cfd86ab2bd88961f96e1e588399635fc75fd5d12615a2e7f767f ]
mount -o remount,rw /system_root
trap 'sync; mount -o remount,ro /system_root' EXIT
rm "$P/etc/init/portkit-phonefarm-soak.rc"
rm "$P/etc/init/portkit-phonefarm-appcheck.rc"
rm "$P/etc/portkit/phonefarm-consistency-soak.sh"
echo OWN_TEMPORARY_DIAGNOSTIC_SERVICES_REMOVED
