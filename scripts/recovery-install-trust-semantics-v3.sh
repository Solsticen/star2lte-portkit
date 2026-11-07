#!/sbin/sh
set -eu
[ "$(getprop ro.boot.em.model)" = SM-G965F ]
mountpoint -q /system_root
p=/system_root/system/framework/services.jar
src=/data/local/tmp/services-v3-candidate.jar
old=30abe33c535199d27b05f616ccdab8d0fcda771b1092b1ddb7ea06f427dd989a
new=a253e5d3182c36611292ded64e12b30177dd41afa96ff5bba348955c562b6a20
sha() { sha256sum "$1" | cut -d ' ' -f 1; }
[ "$(sha "$p")" = "$old" ]
[ "$(sha "$src")" = "$new" ]
backup=/cache/portkit-before-trust-semantics-v3
mkdir -p "$backup"
if [ -e "$backup/services.jar" ]; then
    [ "$(sha "$backup/services.jar")" = "$old" ]
else
    cp -p "$p" "$backup/services.jar"
    [ "$(sha "$backup/services.jar")" = "$old" ]
fi
mount -o remount,rw /system_root
trap 'sync; mount -o remount,ro /system_root' EXIT
cp "$src" "$p"
chown 0:0 "$p"
chmod 0644 "$p"
chcon u:object_r:system_file:s0 "$p"
[ "$(sha "$p")" = "$new" ]
ls -lZ "$p" | grep -q u:object_r:system_file:s0
echo TRUST_SEMANTICS_V3_INSTALLED
