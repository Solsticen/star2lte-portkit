#!/sbin/sh
set -eu
[ "$(getprop ro.boot.em.model)" = SM-G965F ]
mountpoint -q /system_root
mountpoint -q /data
trap 'sync; mount -o remount,ro /system_root' EXIT
p=/system_root/system/framework/services.jar
src=/data/local/tmp/services-v4-candidate.jar
old=a253e5d3182c36611292ded64e12b30177dd41afa96ff5bba348955c562b6a20
new=3fbc61950b2478e61b00bfba73f21501e0a080bf8e2dcd5ae0b3e14d601daae8
sha() { sha256sum "$1" | cut -d ' ' -f 1; }
[ "$(sha "$p")" = "$old" ]
[ "$(sha "$src")" = "$new" ]
backup=/data/local/tmp/portkit-before-trust-semantics-v4
[ ! -L "$backup" ]
mkdir -p "$backup"
if [ -e "$backup/services.jar" ]; then
    [ "$(sha "$backup/services.jar")" = "$old" ]
else
    cp -p "$p" "$backup/services.jar"
    [ "$(sha "$backup/services.jar")" = "$old" ]
fi
mount -o remount,rw /system_root
cp "$src" "$p"
chown 0:0 "$p"
chmod 0644 "$p"
chcon u:object_r:system_file:s0 "$p" || true
ls -lZ "$p" > "$backup/installed-metadata.txt"
grep -q u:object_r:system_file:s0 "$backup/installed-metadata.txt"
[ "$(sha "$p")" = "$new" ]
echo TRUST_SEMANTICS_V4_INSTALLED
