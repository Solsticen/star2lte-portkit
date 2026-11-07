#!/sbin/sh
# Explicit fresh operation: USERDATA and CACHE only. No protected state cloning.
set -eu
/sbin/sh /tmp/portkit-universal/preflight.sh >/tmp/portkit-universal/preflight.txt
grep -qx 'LAYOUT_READY=1' /tmp/portkit-universal/preflight.txt
B=/dev/block/platform/11120000.ufs/by-name
[ -x /sbin/mke2fs ]
for path in /sdcard /data /cache; do
    if mountpoint -q "$path"; then umount "$path"; fi
done
while read -r source rest; do
    resolved="$(readlink -f "$source" 2>/dev/null || true)"
    case "$resolved" in /dev/block/sda21|/dev/block/sda25) exit 1 ;; esac
done </proc/mounts
for pair in USERDATA:data CACHE:cache; do
    part="${pair%:*}";label="${pair#*:}"
    /sbin/mke2fs -t ext4 -b 4096 -F -L "$label" -O extent,uninit_bg,dir_index,filetype,has_journal,^64bit,^metadata_csum "$B/$part" >"/tmp/portkit-universal/format-$part.log" 2>&1
done
mount -t ext4 "$B/USERDATA" /data
mkdir -p /data/media/0
chown 1023:1023 /data/media /data/media/0
chmod 0770 /data/media /data/media/0
uuid="$(blkid -s UUID -o value "$B/USERDATA")"
[ -n "$uuid" ]
umask 077
echo "PORTKIT_UNIVERSAL_FRESH:$uuid:$(getprop ro.boot.em.model)" >/data/.portkit-universal-fresh
chown 0:0 /data/.portkit-universal-fresh
chmod 600 /data/.portkit-universal-fresh
sync
/sbin/sh /tmp/portkit-universal/stage-check.sh
echo FRESH_DATA_CACHE_READY
