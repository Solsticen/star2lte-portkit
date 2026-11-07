#!/sbin/sh
set -eu
ROOT=/data/local/tmp/portkit-bluetooth-probe-root
VNDK=/mnt/portkit-vaultkeeper1-vndk33
EXPORT=/data/local/tmp/portkit-bluetooth-vk1-symbols-v4
LOOP=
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
[ "$(getprop ro.boot.em.model)" = SM-G965F ]
mountpoint -q /system_root
mountpoint -q /vendor
[ ! -e "$EXPORT" ]
mkdir -p "$ROOT/system" "$ROOT/vendor" "$ROOT/apex/com.android.vndk.v33" "$ROOT/apex/com.android.runtime/lib64/bionic" "$ROOT/dev" "$ROOT/proc" "$ROOT/linkerconfig" "$VNDK" "$EXPORT"
ln -sfn /system/etc "$ROOT/etc"
sed -e '/^dir.vendor = \/vendor\/bin\//a dir.vendor = /vendor/lib64/' -e '/^dir.system = \/system\/bin\//a dir.system = /system/lib64/' /data/local/tmp/portkit-generated-linker.txt > "$ROOT/linkerconfig/ld.config.txt"
LOOP=$(losetup -f)
losetup "$LOOP" /cache/portkit-vndk33-payload.img
mount -t ext4 -o ro "$LOOP" "$VNDK"
mount --bind /system_root/system "$ROOT/system"
mount --bind /vendor "$ROOT/vendor"
mount --bind "$VNDK" "$ROOT/apex/com.android.vndk.v33"
mount --bind /system_root/system/lib64/bootstrap "$ROOT/apex/com.android.runtime/lib64/bionic"
mount --bind /dev "$ROOT/dev"
mount --bind /proc "$ROOT/proc"
mkdir -p "$ROOT/apex/com.android.art/lib64"
cp /cache/libnativehelper.so "$ROOT/apex/com.android.art/lib64/libnativehelper.so"
mkdir -p "$ROOT/apex/com.android.os.statsd/lib64"
cp /cache/libstatssocket.so "$ROOT/apex/com.android.os.statsd/lib64/libstatssocket.so"
mkdir -p "$ROOT/apex/com.android.i18n"
tar xf /data/local/tmp/i18n-probe-lib64.tar -C "$ROOT/apex/com.android.i18n"
: > "$EXPORT/paths.txt"
for TARGET in /system/lib64/libbluetooth_jni.so; do
    NAME=$(printf '%s' "$TARGET" | tr '/' '_')
    # --list never executes entrypoints or constructors; symbol audit follows.
    LD_LIBRARY_PATH= chroot "$ROOT" /system/bin/bootstrap/linker64 --list "$TARGET" > "$EXPORT/$NAME.list"
    cat "$EXPORT/$NAME.list"
    { printf '%s\n' "$TARGET"; awk '/=> \/(vendor|system|apex)\// {print $3}' "$EXPORT/$NAME.list"; } >> "$EXPORT/paths.txt"
done
sort -u "$EXPORT/paths.txt" > "$EXPORT/paths-sorted.txt"
for LIBPATH in $(cat "$EXPORT/paths-sorted.txt"); do
    NAME=$(printf '%s' "$LIBPATH" | tr '/' '_')
    cp "$ROOT$LIBPATH" "$EXPORT/$NAME"
done
tar czf /data/local/tmp/portkit-bluetooth-vk1-symbols.tar.gz -C "$EXPORT" .
echo PORTKIT_VAULTKEEPER1_LINKER_LIST_COMPLETE_NO_ENTRYPOINT_EXECUTION
