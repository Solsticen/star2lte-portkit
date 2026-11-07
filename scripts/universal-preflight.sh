#!/sbin/sh
# Read-only geometry audit unless invoked with the explicit --install mode.
set -eu
B=/dev/block/platform/11120000.ufs/by-name
fail() { echo "PORTKIT_ERROR:$*" >&2; exit 1; }
model="$(getprop ro.boot.em.model)"
bootloader="$(getprop ro.bootloader)"
revision="$(getprop ro.boot.revision)"
case "$model:$bootloader" in SM-G965F:G965F*|SM-G965N:G965N*) ;; *) fail "Unsupported physical model/bootloader" ;; esac
case "$revision" in ''|*[!0-9]*) fail "Invalid hardware revision" ;; esac
[ "$revision" -ge 26 ] && [ "$revision" -le 255 ] || fail "BOOT DTBH requires revision 26..255"
[ "$(id -u)" = 0 ] || fail "Recovery root required"
[ "$(cat /sys/block/sda/queue/logical_block_size)" = 4096 ] || fail "Unsupported logical sector"
disk_bytes="$(blockdev --getsize64 /dev/block/sda)"
# Some legacy recoveries have a 32-bit shell arithmetic implementation, even
# with a 64-bit kernel. awk's double integers are exact at these disk sizes.
case "$disk_bytes" in ''|*[!0-9]*) fail "Invalid disk size" ;; esac
awk -v n="$disk_bytes" 'BEGIN {exit !(n >= 32000000000 && n < 9007199254740992)}' || fail "Disk too small/large"
awk -v n="$disk_bytes" 'BEGIN {exit !(n % 4096 == 0)}' || fail "Unaligned disk size"
disk_sectors="$(awk -v n="$disk_bytes" 'BEGIN {printf "%.0f", n / 4096}')"
userdata_bytes="$(awk -v n="$disk_sectors" 'BEGIN {printf "%.0f", (n - 6 - 3182976 + 1) * 4096}')"
awk -v n="$userdata_bytes" 'BEGIN {exit !(n >= 1073741824)}' || fail "Insufficient userdata capacity"

check() {
    name="$1"; node="$2"; start="$3"; bytes="$4"
    [ "$(readlink -f "$B/$name")" = "/dev/block/$node" ] || return 1
    [ "$(cat /sys/class/block/$node/start)" = "$start" ] || return 1
    [ "$(blockdev --getsize64 "$B/$name")" = "$bytes" ] || return 1
}
# Exact measured prefix. Never write or format these state/bootloader partitions
# except BOOT itself, which receives the selected release kernel/ramdisk.
while read -r number name start count; do
    check "$name" "sda$number" "$((start * 8))" "$((count * 4096))" || fail "Protected prefix mismatch: $name"
done <<'PREFIX'
1 BOTA0 1024 1024
2 BOTA1 2048 2048
3 EFS 4096 5120
4 PARAM 9216 2048
5 UP_PARAM 11264 2048
6 KEYSTORAGE 13312 2
7 BOTA2 13314 2048
8 DTB 15362 2048
9 DTBO 17410 2048
10 BOOT 19458 14080
11 RECOVERY 33538 16638
12 RADIO 50176 12800
13 NAD_REFER 62976 256
14 PERSISTENT 63232 128
15 MISC 63360 256
16 STEADY 63616 1024
17 DQMDBG 64640 4096
PREFIX
for pair in 18:SYSTEM 19:VENDOR 20:ODM 21:CACHE 22:HIDDEN 23:OMR 24:CP_DEBUG 25:USERDATA; do
    number="${pair%:*}"; name="${pair#*:}"
    [ "$(readlink -f "$B/$name")" = "/dev/block/sda$number" ] || fail "Partition name/index mismatch: $name"
done
[ "$(cat /sys/class/block/sda18/start)" = 549888 ] || fail "SYSTEM crosses protected prefix"
[ ! -e /sys/class/block/sda26 ] || fail "Unexpected extra partitions"
ready=1
check SYSTEM sda18 549888 9961472000 || ready=0
check VENDOR sda19 20005888 1363148800 || ready=0
check ODM sda20 22668288 734003200 || ready=0
check CACHE sda21 24101888 629145600 || ready=0
check HIDDEN sda22 25330688 10485760 || ready=0
check OMR sda23 25351168 52428800 || ready=0
check CP_DEBUG sda24 25453568 5242880 || ready=0
check USERDATA sda25 25463808 "$userdata_bytes" || ready=0
echo "MODEL=$model"
echo "BOOTLOADER=$bootloader"
echo "REVISION=$revision"
echo "DISK_BYTES=$disk_bytes"
echo "USERDATA_BYTES=$userdata_bytes"
echo "LAYOUT_READY=$ready"
echo PROTECTED_PREFIX_PASS
if [ "${1:-}" = --install ]; then
    [ "$ready" = 1 ] || fail "Prepare layout before installing"
    awk '$2 ~ /^\/apex\// {print $2}' /proc/mounts | sort -r | while read -r path; do umount "$path"; done
    for path in /sdcard /cache /omr /preload /vendor /odm /system /system_root; do
        if mountpoint -q "$path"; then umount "$path"; fi
    done
    # /data may contain only the verified fresh staging filesystem.
    /sbin/sh /tmp/portkit-universal/stage-check.sh
    while read -r source rest; do
        resolved="$(readlink -f "$source" 2>/dev/null || true)"
        case "$resolved" in /dev/block/sda18|/dev/block/sda19|/dev/block/sda20) fail "OS partition still mounted" ;; esac
    done </proc/mounts
fi
