#!/sbin/sh
set -eu
B=/dev/block/platform/11120000.ufs/by-name
marker=/data/.portkit-universal-fresh
mountpoint -q /data
[ ! -L "$marker" ] && [ -f "$marker" ]
[ "$(ls -ln "$marker" | awk '{print $1 ":" $3 ":" $4}')" = '-rw-------:0:0' ]
uuid="$(blkid -s UUID -o value "$B/USERDATA")"
[ "$(cat "$marker")" = "PORTKIT_UNIVERSAL_FRESH:$uuid:$(getprop ro.boot.em.model)" ]
for path in /data/* /data/.[!.]* /data/..?*; do
    [ -e "$path" ] || [ -L "$path" ] || continue
    case "$path" in /data/lost+found|/data/media|"$marker") ;; *) exit 1 ;; esac
done
[ -d /data/media/0 ] && [ ! -L /data/media ] && [ ! -L /data/media/0 ]
for path in /data/media/* /data/media/.[!.]* /data/media/..?*; do
    [ -e "$path" ] || [ -L "$path" ] || continue
    [ "$path" = /data/media/0 ]
done
for path in /data/media/0/* /data/media/0/.[!.]* /data/media/0/..?*; do
    [ -e "$path" ] || [ -L "$path" ] || continue
    [ "$path" = /data/media/0/PortKit_Universal_G965FN_Android16-sign.zip ]
    [ -f "$path" ] && [ ! -L "$path" ]
done
echo VERIFIED_EMPTY_FRESH_STAGE
