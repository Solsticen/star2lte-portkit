#!/sbin/sh
set -eu
BASE=/dev/block/platform/11120000.ufs/by-name
SYS=/mnt/portkit-install-policy-system
VEN=/mnt/portkit-install-policy-vendor
ODM=/mnt/portkit-install-policy-odm
BACKUP=/sdcard/portkit-before-policy30
POLICY=/cache/portkit-policy30.bin
EXPECTED=4062a455dc27d49aba1b86010ee9c625a95a777bdb4f5ea50bf04d654e0f1829
[ "$(getprop ro.product.device)" = star2lte ]
[ "$(sha256sum "$POLICY" | cut -d ' ' -f 1)" = "$EXPECTED" ]
mkdir -p "$SYS" "$VEN" "$ODM" "$BACKUP"
cleanup() {
    umount "$ODM" 2>/dev/null || true
    umount "$VEN" 2>/dev/null || true
    umount "$SYS" 2>/dev/null || true
}
trap cleanup EXIT
mount -t ext4 -o ro "$BASE/SYSTEM" "$SYS"
mount -t ext4 -o rw "$BASE/VENDOR" "$VEN"
mount -t ext4 -o ro "$BASE/ODM" "$ODM"
[ ! -f "$ODM/etc/selinux/precompiled_sepolicy" ]
[ "$(sha256sum "$VEN/etc/selinux/vendor_sepolicy.cil" | cut -d ' ' -f 1)" = e88193da6b16dc55a4a2e4e10d2cfb61ba42a27686a53018891b3ac7bddec94a ]
TARGET=$VEN/etc/selinux/precompiled_sepolicy
if [ -f "$TARGET" ] && [ ! -f "$BACKUP/precompiled_sepolicy" ]; then
    cp -p "$TARGET" "$BACKUP/precompiled_sepolicy"
fi
cp "$POLICY" "$TARGET"
chown 0:2000 "$TARGET"
chmod 0644 "$TARGET"
chcon u:object_r:vendor_file:s0 "$TARGET"
for partition in plat system_ext product; do
    case "$partition" in
        plat) HASH=$SYS/system/etc/selinux/plat_sepolicy_and_mapping.sha256 ;;
        system_ext) HASH=$SYS/system/system_ext/etc/selinux/system_ext_sepolicy_and_mapping.sha256 ;;
        product) HASH=$SYS/product/etc/selinux/product_sepolicy_and_mapping.sha256 ;;
    esac
    SUFFIX=$partition\_sepolicy_and_mapping.sha256
    [ -s "$HASH" ]
    cp "$HASH" "$TARGET.$SUFFIX"
    chown 0:2000 "$TARGET.$SUFFIX"
    chmod 0644 "$TARGET.$SUFFIX"
    chcon u:object_r:vendor_file:s0 "$TARGET.$SUFFIX"
    cmp "$HASH" "$TARGET.$SUFFIX"
done
sync
[ "$(sha256sum "$TARGET" | cut -d ' ' -f 1)" = "$EXPECTED" ]
ls -lZ "$TARGET" "$TARGET.plat_sepolicy_and_mapping.sha256"
echo 'Precompiled policy30 installed with exact SYSTEM/SYSTEM_EXT/PRODUCT policy identifiers'
