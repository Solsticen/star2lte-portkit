#!/sbin/sh
set -eu
ROOT=/cache/portkit-audio-probe-root
VNDK=/mnt/portkit-audio-vndk33
LOOP=
TARGET=${1:-/vendor/bin/hw/android.hardware.audio.service}
case "$TARGET" in /vendor/bin/hw/android.hardware.audio.service|/vendor/lib/libaudioproxy.so|/vendor/lib/hw/audio.primary.exynos9810.so|/vendor/lib/hw/sound_trigger.primary.exynos9810.so) ;; *) exit 1 ;; esac
cleanup() {
    umount "$ROOT/system/etc/ld.config.arm.txt" 2>/dev/null || true
    for name in proc dev apex/com.android.vndk.v33 vendor system; do
        umount "$ROOT/$name" 2>/dev/null || true
    done
    umount "$VNDK" 2>/dev/null || true
    [ -z "$LOOP" ] || losetup -d "$LOOP"
}
trap cleanup EXIT
[ "$(getprop ro.product.device)" = star2lte ]
[ -x /sbin/twrp ]
mountpoint -q /system_root
mountpoint -q /vendor
mkdir -p "$ROOT/system" "$ROOT/vendor" "$ROOT/apex/com.android.vndk.v33" "$ROOT/dev" "$ROOT/proc" "$VNDK"
ln -sfn /system/etc "$ROOT/etc"
LOOP=$(losetup -f)
losetup "$LOOP" /cache/portkit-vndk33-payload.img
mount -t ext4 -o ro "$LOOP" "$VNDK"
ls "$VNDK/lib" > /cache/portkit-vndk33-lib-inventory.txt
mount --bind /system_root/system "$ROOT/system"
mount --bind /vendor "$ROOT/vendor"
mount --bind "$VNDK" "$ROOT/apex/com.android.vndk.v33"
mount --bind /dev "$ROOT/dev"
mount --bind /proc "$ROOT/proc"
sed '/^dir.vendor = \/vendor\/bin/a dir.vendor = /vendor/lib' /system_root/system/etc/ld.config.arm.txt > /cache/portkit-audio-config-probe.txt
mount --bind /cache/portkit-audio-config-probe.txt "$ROOT/system/etc/ld.config.arm.txt"
# Android linker --list resolves dependencies and exits without running
# the HAL or constructors. Never execute Android init in recovery.
chroot "$ROOT" /system/bin/bootstrap/linker --list "$TARGET" > /cache/portkit-linker-list-current.txt
cat /cache/portkit-linker-list-current.txt
if [ "$TARGET" = /vendor/lib/libaudioproxy.so ]; then
    EXPORT=/cache/portkit-audioproxy-symbols
    mkdir -p "$EXPORT"
    { printf '%s\n' "$TARGET" /system/bin/bootstrap/linker; awk '/=> \/(vendor|system|apex)\// {print $3}' /cache/portkit-linker-list-current.txt; } > "$EXPORT/paths.txt"
    for LIBPATH in $(cat "$EXPORT/paths.txt"); do
        NAME=$(printf '%s' "$LIBPATH" | tr '/' '_')
        cp "$ROOT$LIBPATH" "$EXPORT/$NAME"
    done
    tar cf /cache/portkit-audioproxy-symbols.tar -C "$EXPORT" .
fi
