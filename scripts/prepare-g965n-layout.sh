#!/sbin/sh
# Run --pretend before --apply. Only the measured 256 GB G965N is accepted.
set -eu
[ "$(getprop ro.boot.em.model)" = SM-G965N ]
[ "$(getprop ro.bootloader)" = G965NKSU5FVG2 ]
[ "$(getprop ro.boot.revision)" = 26 ]
[ "$(cat /sys/block/sda/queue/logical_block_size)" = 4096 ]
[ "$(blockdev --getsize64 /dev/block/sda)" = 255902875648 ]
sg() { LD_LIBRARY_PATH=/tmp/portkit-sgdisk-lib /tmp/portkit-linker64 /tmp/portkit-sgdisk "$@"; }
[ "$(sha256sum /tmp/portkit-sgdisk | cut -d ' ' -f1)" = 876291fe8b0b4dcd0c46f16e06944a17560622d75442d1bd96dcca8773a05a06 ]
sg --print /dev/block/sda >/tmp/portkit-gpt-before.txt
awk '$1 ~ /^[0-9]+$/ && $1 >= 1 && $1 <= 17 {print}' /tmp/portkit-gpt-before.txt >/tmp/portkit-gpt-protected-before.txt
[ "$(wc -l </tmp/portkit-gpt-protected-before.txt)" = 17 ]
expected='18 68736 1783935 SYSTEM
19 1783936 1969535 VENDOR
20 1969536 2148735 ODM
21 2148736 2302335 CACHE
22 2302336 2304895 HIDDEN
23 2304896 2317695 OMR
24 2317696 2318975 CP_DEBUG
25 2318976 62476282 USERDATA'
actual="$(awk '$1 ~ /^[0-9]+$/ && $1 >= 18 && $1 <= 25 {print $1, $2, $3, $NF}' /tmp/portkit-gpt-before.txt)"
[ "$actual" = "$expected" ]
set -- --delete=18 --delete=19 --delete=20 --delete=21 --delete=22 --delete=23 --delete=24 --delete=25 \
    --new=18:68736:2500735 --change-name=18:SYSTEM --typecode=18:0700 \
    --new=19:2500736:2833535 --change-name=19:VENDOR --typecode=19:0700 \
    --new=20:2833536:3012735 --change-name=20:ODM --typecode=20:0700 \
    --new=21:3012736:3166335 --change-name=21:CACHE --typecode=21:0700 \
    --new=22:3166336:3168895 --change-name=22:HIDDEN --typecode=22:0700 \
    --new=23:3168896:3181695 --change-name=23:OMR --typecode=23:0700 \
    --new=24:3181696:3182975 --change-name=24:CP_DEBUG --typecode=24:0700 \
    --new=25:3182976:62476282 --change-name=25:USERDATA --typecode=25:0700
mode="$(cat /tmp/portkit-layout-mode)"
case "$mode" in
    --pretend) sg --pretend "$@" --print /dev/block/sda >/tmp/portkit-gpt-planned.txt; cat /tmp/portkit-gpt-planned.txt; echo GPT_PRETEND_ONLY ;;
    --apply)
        # No partition in the changed range may be mounted during GPT writes.
        awk '$2 ~ /^\/apex\// {print $2}' /proc/mounts | sort -r | while read -r path; do umount "$path"; done
        for path in /sdcard /data /cache /omr /preload /vendor /odm /system /system_root; do
            if mountpoint -q "$path"; then umount "$path"; fi
        done
        while read -r source rest; do
            resolved="$(readlink -f "$source" 2>/dev/null || true)"
            case "$resolved" in /dev/block/sda18|/dev/block/sda19|/dev/block/sda20|/dev/block/sda21|/dev/block/sda22|/dev/block/sda23|/dev/block/sda24|/dev/block/sda25) exit 1 ;; esac
        done </proc/mounts
        sg "$@" /dev/block/sda
        sync
        sg --print /dev/block/sda >/tmp/portkit-gpt-after.txt
        awk '$1 ~ /^[0-9]+$/ && $1 >= 1 && $1 <= 17 {print}' /tmp/portkit-gpt-after.txt >/tmp/portkit-gpt-protected-after.txt
        cmp /tmp/portkit-gpt-protected-before.txt /tmp/portkit-gpt-protected-after.txt
        cat /tmp/portkit-gpt-after.txt
        echo GPT_APPLIED_PROTECTED_ROWS_UNCHANGED
        ;;
    *) exit 1 ;;
esac
