#!/sbin/sh
set -eu
MODE=${1:-minimal}
case "$MODE" in minimal|coherent) ;; *) exit 1 ;; esac
PROGRAM=${2:-/vendor/bin/hw/android.hardware.audio.service}
case "$PROGRAM" in /vendor/bin/hw/android.hardware.audio.service|/vendor/lib/hw/audio.primary.exynos9810.so|/vendor/lib/hw/audio.sec_primary.default.so) ;; *) exit 1 ;; esac
ROOT=/cache/portkit-arm32-bridge-probe
EXTRA=/cache/portkit-arm32-bridge-files
VNDK=/mnt/portkit-arm32-bridge-vndk
LOOP=
cleanup() {
    for name in proc dev apex/com.android.vndk.v33 vendor; do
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
mkdir -p "$ROOT/system/bin/bootstrap" "$ROOT/system/lib" "$ROOT/system/etc" "$ROOT/vendor" "$ROOT/apex/com.android.vndk.v33" "$ROOT/dev" "$ROOT/proc" "$VNDK" "$EXTRA"
tar -xf /cache/portkit-arm32-platform-bridge.tar -C "$EXTRA"
(cd "$EXTRA" && sha256sum -c SHA256SUMS)
if [ ! -f "$ROOT/.staged" ]; then
    cp -a /system_root/system/lib/. "$ROOT/system/lib/"
    cp /system_root/system/bin/bootstrap/linker "$ROOT/system/bin/bootstrap/linker"
    touch "$ROOT/.staged"
fi
cp /system_root/system/etc/ld.config.arm.txt "$ROOT/system/etc/ld.config.arm.txt"
sed -i 's@namespace.default.search.paths = /odm/lib:/vendor/lib@namespace.default.search.paths = /odm/lib:/odm/lib/hw:/vendor/lib:/vendor/lib/hw@' "$ROOT/system/etc/ld.config.arm.txt"
sed -i '/^dir.vendor = \/vendor\/bin/a dir.vendor = /vendor/lib' "$ROOT/system/etc/ld.config.arm.txt"
sed -i 's/liblog.so:libz.so:libnativewindow.so:libsync.so/libbinder_ndk.so:liblog.so:libz.so:libnativewindow.so:libsync.so:libvndksupport.so:libcgrouprc.so/' "$ROOT/system/etc/ld.config.arm.txt"
sed -i '/^\[vendor\]/,/^\[system\]/s/^namespace.vndk.links = runtime,default$/namespace.vndk.links = runtime,default,system/' "$ROOT/system/etc/ld.config.arm.txt"
sed -i '/^namespace.system.isolated = true/i namespace.vndk.link.system.shared_libs = libbinder_ndk.so:liblog.so:libz.so:libnativewindow.so:libsync.so:libvndksupport.so:libcgrouprc.so' "$ROOT/system/etc/ld.config.arm.txt"
for name in libbinder_ndk.so liblog.so libsync.so libz.so libvndksupport.so libcgrouprc.so; do
    cp "$EXTRA/$name" "$ROOT/system/lib/$name"
done
if [ "$MODE" = coherent ]; then
    for name in libbinder.so libutils.so libcutils.so libbase.so libc++.so; do
        cp "$EXTRA/$name" "$ROOT/system/lib/$name"
    done
fi
ln -sfn /system/etc "$ROOT/etc"
LOOP=$(losetup -f)
losetup "$LOOP" /cache/portkit-vndk33-payload.img
mount -t ext4 -o ro "$LOOP" "$VNDK"
mount --bind /vendor "$ROOT/vendor"
mount --bind "$VNDK" "$ROOT/apex/com.android.vndk.v33"
mount --bind /dev "$ROOT/dev"
mount --bind /proc "$ROOT/proc"
# --list skips HAL entry and constructors; resolves relocations only.
chroot "$ROOT" /system/bin/bootstrap/linker --list "$PROGRAM"
