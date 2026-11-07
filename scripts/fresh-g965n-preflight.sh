#!/sbin/sh
# This is a FRESH installer: USERDATA is erased after all preflight checks pass.
set -eu
B=/dev/block/platform/11120000.ufs/by-name
[ "$(getprop ro.boot.em.model)" = SM-G965N ]
[ "$(getprop ro.bootloader)" = G965NKSU5FVG2 ]
[ "$(getprop ro.boot.revision)" = 26 ]
[ "$(cat /sys/block/sda/queue/logical_block_size)" = 4096 ]
[ -x /sbin/mke2fs ]
# Check both partition size and position. Linux sysfs start/size are 512-byte
# units, even on this disk with 4096-byte logical sectors.
check() {
    name="$1"; node="$2"; start="$3"; size="$4"
    [ "$(readlink -f "$B/$name")" = "/dev/block/$node" ]
    [ "$(cat /sys/class/block/$node/start)" = "$start" ]
    [ "$(blockdev --getsize64 "$B/$name")" = "$size" ]
}
check SYSTEM sda18 549888 9961472000
check VENDOR sda19 20005888 1363148800
check ODM sda20 22668288 734003200
check CACHE sda21 24101888 629145600
check HIDDEN sda22 25330688 10485760
check OMR sda23 25351168 52428800
check CP_DEBUG sda24 25453568 5242880
check USERDATA sda25 25463808 242865385472
check BOOT sda10 155664 57671680
staged=0
marker=/data/.portkit-fresh-20261007
rm -f /tmp/portkit-use-prepared-data
if [ -e "$marker" ]; then
    mountpoint -q /data
    [ ! -L "$marker" ]
    [ "$(ls -ln "$marker" | awk '{print $1 ":" $3 ":" $4}')" = '-rw-------:0:0' ]
    uuid="$(blkid -s UUID -o value "$B/USERDATA")"
    [ "$(cat "$marker")" = "PORTKIT_FRESH_G965N_20261007:$uuid" ]
    # No Android data or arbitrary files may survive this alternative route.
    for path in /data/* /data/.[!.]* /data/..?*; do
        [ -e "$path" ] || continue
        case "$path" in /data/lost+found|/data/media|"$marker") ;; *) exit 1 ;; esac
    done
    [ -d /data/media/0 ] && [ ! -L /data/media ] && [ ! -L /data/media/0 ]
    for path in /data/media/* /data/media/.[!.]* /data/media/..?*; do
        [ -e "$path" ] || continue
        [ "$path" = /data/media/0 ]
    done
    for path in /data/media/0/* /data/media/0/.[!.]* /data/media/0/..?*; do
        [ -e "$path" ] || continue
        [ "$path" = /data/media/0/PortKit_OneUI8_Android16_G965N_v4-fresh-sign.zip ]
        [ -f "$path" ] && [ ! -L "$path" ]
    done
    staged=1
    echo FRESH_PREPARED_USERDATA_VALIDATED >/tmp/portkit-use-prepared-data
fi
# Drop mounted APEX loop payloads before unmounting old system.
awk '$2 ~ /^\/apex\// {print $2}' /proc/mounts | sort -r | while read -r path; do umount "$path"; done
for path in /sdcard /data /cache /omr /preload /vendor /odm /system /system_root; do
    if [ "$staged" = 1 ]; then case "$path" in /data|/sdcard) continue ;; esac; fi
    if mountpoint -q "$path"; then umount "$path"; fi
done
for node in sda18 sda19 sda20 sda21 sda22 sda23 sda24 sda25; do
    [ "$staged" = 1 ] && [ "$node" = sda25 ] && continue
    if grep -q "^/dev/block/$node " /proc/mounts; then exit 1; fi
done
echo FRESH_G965N_PREFLIGHT_PASS
