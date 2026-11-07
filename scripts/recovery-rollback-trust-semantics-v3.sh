#!/sbin/sh
set -eu
[ "$(getprop ro.boot.em.model)" = SM-G965F ]
mountpoint -q /system_root
p=/system_root/system/framework/services.jar
backup=/cache/portkit-before-trust-semantics-v3/services.jar
sha() { sha256sum "$1" | cut -d ' ' -f 1; }
[ "$(sha "$p")" = a253e5d3182c36611292ded64e12b30177dd41afa96ff5bba348955c562b6a20 ]
[ "$(sha "$backup")" = 30abe33c535199d27b05f616ccdab8d0fcda771b1092b1ddb7ea06f427dd989a ]
mount -o remount,rw /system_root
trap 'sync; mount -o remount,ro /system_root' EXIT
cp "$backup" "$p"
chown 0:0 "$p"
chmod 0644 "$p"
chcon u:object_r:system_file:s0 "$p"
[ "$(sha "$p")" = "$(sha "$backup")" ]
echo TRUST_SEMANTICS_V2_RESTORED
