#!/sbin/sh
set -eu
[ "$(getprop ro.product.device)" = star2lte ]
[ -x /sbin/twrp ]
OUT=${1:-/cache/portkit-after-vintf}
case "$OUT" in /cache/portkit-after-vintf|/cache/portkit-after-arm32-bridge|/cache/portkit-after-native32-logger) ;; *) exit 1 ;; esac
mkdir -p "$OUT" "$OUT/tombstones" "$OUT/dropbox"
uname -a > "$OUT/recovery-state.txt"
date -u >> "$OUT/recovery-state.txt"
head -c 38973456 /dev/block/platform/11120000.ufs/by-name/BOOT | sha256sum >> "$OUT/recovery-state.txt"
if [ -r /proc/last_kmsg ]; then
    cat /proc/last_kmsg > "$OUT/last_kmsg.txt"
fi
if [ -r /sys/fs/pstore/pmsg-ramoops-0 ]; then
    cat /sys/fs/pstore/pmsg-ramoops-0 > "$OUT/pmsg.bin"
fi
ls -lt /data/tombstones > "$OUT/tombstone-list.txt" 2>/dev/null || true
ls -lt /data/system/dropbox > "$OUT/dropbox-list.txt" 2>/dev/null || true
for NAME in portkit-bootlog-launch.txt portkit-generated-linker.txt portkit-bootlog.txt portkit-bootlog.txt.1 portkit-bootlog.txt.2; do
    [ ! -f "/data/local/tmp/$NAME" ] || cp -p "/data/local/tmp/$NAME" "$OUT/$NAME"
done
# Copy a bounded set of recent nonempty crash reports, not application data.
count=0
for path in $(ls -t /data/tombstones/tombstone_* 2>/dev/null); do
    case "$path" in *.pb) continue ;; esac
    [ -s "$path" ] || continue
    cp -p "$path" "$OUT/tombstones/"
    count=$((count + 1))
    [ "$count" -lt 6 ] || break
done
count=0
for path in $(ls -t /data/system/dropbox/* 2>/dev/null); do
    case "$path" in */system_server_crash@*|*/system_server_watchdog@*|*/SYSTEM_BOOT@*|*/SYSTEM_RESTART@*) ;; *) continue ;; esac
    [ -s "$path" ] || continue
    cp -p "$path" "$OUT/dropbox/"
    count=$((count + 1))
    [ "$count" -lt 6 ] || break
done
ls -lh "$OUT"
echo 'Post-VINTF boot diagnostics collected'
