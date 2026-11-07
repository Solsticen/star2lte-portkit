#!/sbin/sh
# Compile only. Never execute Android init or load a policy into recovery.
set -eu
ROOT=/mnt/portkit-policy30
BASE=/dev/block/platform/11120000.ufs/by-name
cleanup() {
    for path in cache proc dev odm vendor; do
        umount "$ROOT/$path" 2>/dev/null || true
    done
    umount "$ROOT" 2>/dev/null || true
}
trap cleanup EXIT
mountpoint -q /system_root
mountpoint -q /vendor
mount -o bind /system_root "$ROOT"
mount -o bind /vendor "$ROOT/vendor"
if mountpoint -q /odm; then mount -o bind /odm "$ROOT/odm"; fi
mount -o bind /dev "$ROOT/dev"
mount -o bind /proc "$ROOT/proc"
mount -o bind /cache "$ROOT/cache"
VER=$(cat "$ROOT/vendor/etc/selinux/plat_sepolicy_vers.txt")
[ "$VER" = 33.0 ]
set -- /system/etc/selinux/plat_sepolicy.cil -m -M true -G -N -c 30 \
    /system/etc/selinux/mapping/33.0.cil \
    -o /cache/portkit-panel-label-policy30.bin -f /dev/null
for file in \
    /system/etc/selinux/mapping/33.0.compat.cil \
    /system_ext/etc/selinux/system_ext_sepolicy.cil \
    /system_ext/etc/selinux/mapping/33.0.cil \
    /system_ext/etc/selinux/mapping/33.0.compat.cil \
    /product/etc/selinux/product_sepolicy.cil \
    /product/etc/selinux/mapping/33.0.cil \
    /vendor/etc/selinux/plat_pub_versioned.cil \
    /vendor/etc/selinux/vendor_sepolicy.cil \
    /odm/etc/selinux/odm_sepolicy.cil; do
    physical="$ROOT$file"
    case "$file" in
        /system_ext/*) physical="$ROOT/system$file" ;;
    esac
    if [ -f "$physical" ]; then set -- "$@" "$file"; fi
done
GENFS=202404
if [ -f "$ROOT/vendor/etc/selinux/genfs_labels_version.txt" ]; then
    GENFS=$(cat "$ROOT/vendor/etc/selinux/genfs_labels_version.txt")
fi
GENFS_FILE=/system/etc/selinux/plat_sepolicy_genfs_$GENFS.cil
if [ -f "$ROOT$GENFS_FILE" ]; then set -- "$@" "$GENFS_FILE"; fi
set -- "$@" /cache/portkit-panel-label.cil
printf '%s\n' "$@" > /cache/portkit-policy30-args.txt
chroot "$ROOT" /system/bin/secilc "$@" > /cache/portkit-panel-label-compile.log 2>&1
ls -l /cache/portkit-panel-label-policy30.bin
sha256sum /cache/portkit-panel-label-policy30.bin
cat /cache/portkit-panel-label-compile.log
