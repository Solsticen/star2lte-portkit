#!/sbin/sh
# GPT transaction for accepted F/N geometry. --pretend is read-only.
set -eu
R=/tmp/portkit-universal
SG="$R/sgdisk-static"
/sbin/sh "$R/preflight.sh" >"$R/layout-preflight.txt"
[ -x "$SG" ]
[ "$(sha256sum "$SG" | cut -d ' ' -f1)" = "$(cat "$R/sgdisk.sha256")" ]
"$SG" --version >"$R/sgdisk-version.txt"
disk_bytes="$(blockdev --getsize64 /dev/block/sda)"
# Keep sector arithmetic within the legacy shell's signed 32-bit range.
awk -v n="$disk_bytes" 'BEGIN {exit !(n <= 1099511627776)}'
last="$(awk -v n="$disk_bytes" 'BEGIN {printf "%.0f", n / 4096 - 6}')"
"$SG" --print /dev/block/sda >"$R/gpt-before.txt"
protected() {
    for i in 1 2 3 4 5 6 7 8 9 10 11 12 13 14 15 16 17; do
        "$SG" --info="$i" /dev/block/sda
    done
    "$SG" --print /dev/block/sda | grep 'Disk identifier'
}
protected >"$R/protected-before.txt"
# Verify GPT names/positions against the kernel view before editing anything.
awk '$1 ~ /^[0-9]+$/ && $1 >= 18 && $1 <= 25 {print $1, $NF}' "$R/gpt-before.txt" >"$R/names-before.txt"
cat >"$R/names-required.txt" <<'NAMES'
18 SYSTEM
19 VENDOR
20 ODM
21 CACHE
22 HIDDEN
23 OMR
24 CP_DEBUG
25 USERDATA
NAMES
cmp "$R/names-before.txt" "$R/names-required.txt"
set -- "${1:---pretend}" \
    --delete=18 --delete=19 --delete=20 --delete=21 --delete=22 --delete=23 --delete=24 --delete=25 \
    --new=18:68736:2500735 --change-name=18:SYSTEM --typecode=18:0700 \
    --new=19:2500736:2833535 --change-name=19:VENDOR --typecode=19:0700 \
    --new=20:2833536:3012735 --change-name=20:ODM --typecode=20:0700 \
    --new=21:3012736:3166335 --change-name=21:CACHE --typecode=21:0700 \
    --new=22:3166336:3168895 --change-name=22:HIDDEN --typecode=22:0700 \
    --new=23:3168896:3181695 --change-name=23:OMR --typecode=23:0700 \
    --new=24:3181696:3182975 --change-name=24:CP_DEBUG --typecode=24:0700 \
    "--new=25:3182976:$last" --change-name=25:USERDATA --typecode=25:0700
mode="$1";shift
case "$mode" in
    --pretend)
        "$SG" --pretend "$@" --print /dev/block/sda >"$R/gpt-planned.txt"
        cat "$R/gpt-planned.txt"
        protected >"$R/protected-after.txt"
        cmp "$R/protected-before.txt" "$R/protected-after.txt"
        echo LAYOUT_PRETEND_PROTECTED_STATE_UNCHANGED
        ;;
    --apply)
        awk '$2 ~ /^\/apex\// {print $2}' /proc/mounts | sort -r | while read -r path; do umount "$path"; done
        for path in /sdcard /data /cache /omr /preload /vendor /odm /system /system_root; do
            if mountpoint -q "$path"; then umount "$path"; fi
        done
        while read -r source rest; do
            resolved="$(readlink -f "$source" 2>/dev/null || true)"
            case "$resolved" in /dev/block/sda18|/dev/block/sda19|/dev/block/sda20|/dev/block/sda21|/dev/block/sda22|/dev/block/sda23|/dev/block/sda24|/dev/block/sda25) exit 1 ;; esac
        done </proc/mounts
        "$SG" "$@" /dev/block/sda >"$R/gpt-apply.log" 2>&1
        sync
        protected >"$R/protected-after.txt"
        cmp "$R/protected-before.txt" "$R/protected-after.txt"
        "$SG" --verify /dev/block/sda >"$R/gpt-verify.txt"
        cat "$R/gpt-apply.log" "$R/gpt-verify.txt"
        echo LAYOUT_APPLIED_PROTECTED_ENTRIES_UNCHANGED_REBOOT_RECOVERY_REQUIRED
        ;;
    *) exit 1 ;;
esac
