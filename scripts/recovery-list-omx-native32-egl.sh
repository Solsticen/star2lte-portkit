#!/sbin/sh
set -eu
[ -x /sbin/twrp ]
[ "$(getprop ro.boot.em.model)" = SM-G965F ]
BASE=/data/local/tmp/portkit-omx-egl-probe
ROOT=$BASE/root
VNDK=$BASE/vndk33
LOOP=
cleanup() {
    umount "$ROOT/system/etc/ld.config.arm.txt" 2>/dev/null || true
    umount "$ROOT/system/lib/native32" 2>/dev/null || true
    for name in proc dev apex/com.android.vndk.v33 vendor system; do
        umount "$ROOT/$name" 2>/dev/null || true
    done
    umount "$VNDK" 2>/dev/null || true
    [ -z "$LOOP" ] || losetup -d "$LOOP"
}
trap cleanup EXIT
mountpoint -q /system_root || mount -t ext4 -o ro /dev/block/platform/11120000.ufs/by-name/SYSTEM /system_root
mountpoint -q /vendor || mount -t ext4 -o ro /dev/block/platform/11120000.ufs/by-name/VENDOR /vendor
mkdir -p "$BASE/payload" "$BASE/native32" "$BASE/export" "$ROOT/system" "$ROOT/vendor" "$ROOT/apex/com.android.vndk.v33" "$ROOT/dev" "$ROOT/proc" "$VNDK"
tar xf /data/local/tmp/omx-native32-egl.tar -C "$BASE/payload"
cp -a /system_root/system/lib/native32/. "$BASE/native32/"
while IFS='|' read -r NAME HASH; do
    case "$NAME" in */*|..*|"") exit 1 ;; esac
    [ ! -e "/system_root/system/lib/native32/$NAME" ]
    [ "$(sha256sum "$BASE/payload/$NAME" | cut -d ' ' -f 1)" = "$HASH" ]
    cp "$BASE/payload/$NAME" "$BASE/native32/$NAME"
done < "$BASE/payload/payload.tsv"
LOOP=$(losetup -f)
losetup "$LOOP" /cache/portkit-vndk33-payload.img
mount -t ext4 -o ro "$LOOP" "$VNDK"
mount --bind /system_root/system "$ROOT/system"
mount --bind /vendor "$ROOT/vendor"
mount --bind "$VNDK" "$ROOT/apex/com.android.vndk.v33"
mount --bind /dev "$ROOT/dev"
mount --bind /proc "$ROOT/proc"
mount --bind "$BASE/native32" "$ROOT/system/lib/native32"
ln -sfn /system/etc "$ROOT/etc"
# --list accepts DSOs as roots. Map them to their original namespaces only.
sed -e '/^dir.vendor = \/vendor\/bin/a dir.vendor = /vendor/lib' -e '/^dir.system = \/system\/bin/a dir.system = /system/lib' "$BASE/payload/ld.config.arm.txt" > "$BASE/ld.config.arm.txt"
mount --bind "$BASE/ld.config.arm.txt" "$ROOT/system/etc/ld.config.arm.txt"
for TARGET in /vendor/bin/hw/android.hardware.media.omx@1.0-service /system/lib/native32/libEGL.so /system/lib/native32/libGLESv2.so; do
    NAME=$(printf '%s' "$TARGET" | tr '/' '_')
    chroot "$ROOT" /system/bin/bootstrap/linker --list "$TARGET" > "$BASE/export/$NAME.list"
    printf 'BEGIN_LIST %s\n' "$TARGET"
    cat "$BASE/export/$NAME.list"
    printf 'END_LIST\n'
    { printf '%s\n' "$TARGET" /system/bin/bootstrap/linker; awk '/=> \/(vendor|system|apex)\// {print $3}' "$BASE/export/$NAME.list"; } > "$BASE/export/$NAME.paths"
    while read -r LIBPATH; do
        printf '%s %s\n' "$(sha256sum "$ROOT$LIBPATH" | cut -d ' ' -f 1)" "$LIBPATH"
    done < "$BASE/export/$NAME.paths"
done
echo OMX_EGL_LOADER_LIST_PASS_NO_ANDROID_ENTRYPOINTS_EXECUTED
