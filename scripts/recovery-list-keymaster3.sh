#!/sbin/sh
set -eu
ROOT=/cache/portkit-keymaster3-probe-root
VNDK=/mnt/portkit-keymaster3-vndk33
LOOP=
TARGET=${1:-/vendor/bin/hw/android.hardware.keymaster@3.0-service}
case "$TARGET" in /vendor/bin/hw/android.hardware.keymaster@3.0-service|/vendor/lib64/hw/android.hardware.keymaster@3.0-impl.so|/vendor/lib64/hw/keystore.mdfpp.so) ;; *) exit 1 ;; esac
cleanup() {
    for name in proc dev apex/com.android.runtime/lib64/bionic apex/com.android.vndk.v33 vendor system; do
        umount "$ROOT/$name" 2>/dev/null || true
    done
    umount "$VNDK" 2>/dev/null || true
    [ -z "$LOOP" ] || losetup -d "$LOOP"
}
trap cleanup EXIT
[ -x /sbin/twrp ]
[ "$(getprop ro.product.device)" = star2lte ]
mountpoint -q /system_root
mountpoint -q /vendor
mkdir -p "$ROOT/system" "$ROOT/vendor" "$ROOT/apex/com.android.vndk.v33" "$ROOT/apex/com.android.runtime/lib64/bionic" "$ROOT/dev" "$ROOT/proc" "$ROOT/linkerconfig" "$VNDK"
ln -sfn /system/etc "$ROOT/etc"
sed '/^dir.vendor = \/vendor\/bin/a dir.vendor = /vendor/lib64' /data/local/tmp/portkit-generated-linker.txt > "$ROOT/linkerconfig/ld.config.txt"
LOOP=$(losetup -f)
losetup "$LOOP" /cache/portkit-vndk33-payload.img
mount -t ext4 -o ro "$LOOP" "$VNDK"
mount --bind /system_root/system "$ROOT/system"
mount --bind /vendor "$ROOT/vendor"
mount --bind "$VNDK" "$ROOT/apex/com.android.vndk.v33"
mount --bind /system_root/system/lib64/bootstrap "$ROOT/apex/com.android.runtime/lib64/bionic"
mount --bind /dev "$ROOT/dev"
mount --bind /proc "$ROOT/proc"
# --list skips HAL entry points and constructors.
LD_LIBRARY_PATH=/vendor/lib64/keymaster3 chroot "$ROOT" /system/bin/bootstrap/linker64 --list "$TARGET" > /cache/portkit-keymaster3-linker-list.txt
cat /cache/portkit-keymaster3-linker-list.txt
EXPORT=/cache/portkit-keymaster3-symbols
mkdir -p "$EXPORT"
{ printf '%s\n' "$TARGET" /system/bin/bootstrap/linker64; awk '/=> \/(vendor|system|apex)\// {print $3}' /cache/portkit-keymaster3-linker-list.txt; } > "$EXPORT/paths.txt"
for LIBPATH in $(cat "$EXPORT/paths.txt"); do
    NAME=$(printf '%s' "$LIBPATH" | tr '/' '_')
    cp "$ROOT$LIBPATH" "$EXPORT/$NAME"
done
tar cf /cache/portkit-keymaster3-symbols.tar -C "$EXPORT" .
