#!/sbin/sh
set -eu
SYS=/mnt/portkit-abi-system
LEGACY=/mnt/portkit-runtime-legacy
BACKUP=/cache/portkit-abi32-before
check() { [ "$(sha256sum "$1" | cut -d ' ' -f 1)" = "$2" ]; }
[ "$(getprop ro.product.device)" = star2lte ]
mountpoint -q "$SYS"
mountpoint -q "$LEGACY"
check /cache/portkit-bootstrap-linker32 ac0b1fefbed50e1f99f2bf5d889c1655b85780bbf08f7788101834159557d6ef
check /cache/portkit-ld.config.arm.txt b706f309b25089361efb6a52a36feee289ce0ce282216ee95cb3f8d81a36d41f
check "$LEGACY/lib/bionic/libc.so" 9322d890bce3ab5c300fc371065ac8c0a5d92a1409ed5afb379fa29f65aa072d
check "$LEGACY/lib/bionic/libm.so" a3bdd22b2633a573bbd28fee0b35bad777b732beb6f03de583b54fe6c23654ae
check "$LEGACY/lib/bionic/libdl.so" 9c4c4d5c4bfea8e1a61c3d5b9cb52718e575c35094ee4c6cdb86c9cf108283e9
check "$LEGACY/lib/bionic/libdl_android.so" 9f1968a8ed7cc261194d42a137c5f1a04d663412354a566c7b73ab42c6b2617c
[ "$(readlink "$SYS/system/bin/linker")" = /apex/com.android.runtime/bin/linker ]
[ ! -e "$SYS/system/bin/bootstrap/linker" ]
[ ! -e "$SYS/system/etc/ld.config.arm.txt" ]
[ ! -d "$SYS/system/lib/bootstrap" ]
mkdir -p "$BACKUP"
[ ! -e "$BACKUP/linker-original-target.txt" ]
readlink "$SYS/system/bin/linker" > "$BACKUP/linker-original-target.txt"
mount -o remount,rw "$SYS"
trap 'sync; mount -o remount,ro "$SYS"' EXIT
mkdir -p "$SYS/system/lib/bootstrap"
cp /cache/portkit-bootstrap-linker32 "$SYS/system/bin/bootstrap/linker"
chown 0:2000 "$SYS/system/bin/bootstrap/linker"
chmod 0755 "$SYS/system/bin/bootstrap/linker"
chcon u:object_r:system_linker_exec:s0 "$SYS/system/bin/bootstrap/linker"
for name in libc.so libm.so libdl.so libdl_android.so; do
    cp "$LEGACY/lib/bionic/$name" "$SYS/system/lib/bootstrap/$name"
    chown 0:0 "$SYS/system/lib/bootstrap/$name"
    chmod 0644 "$SYS/system/lib/bootstrap/$name"
    chcon u:object_r:system_lib_file:s0 "$SYS/system/lib/bootstrap/$name"
done
chown 0:0 "$SYS/system/lib/bootstrap"
chmod 0755 "$SYS/system/lib/bootstrap"
chcon u:object_r:system_lib_file:s0 "$SYS/system/lib/bootstrap"
cp /cache/portkit-ld.config.arm.txt "$SYS/system/etc/ld.config.arm.txt"
chown 0:0 "$SYS/system/etc/ld.config.arm.txt"
chmod 0644 "$SYS/system/etc/ld.config.arm.txt"
chcon u:object_r:system_file:s0 "$SYS/system/etc/ld.config.arm.txt"
ln -sfn /system/bin/bootstrap/linker "$SYS/system/bin/linker"
chown -h 0:0 "$SYS/system/bin/linker"
chcon -h u:object_r:system_linker_exec:s0 "$SYS/system/bin/linker"
check "$SYS/system/bin/bootstrap/linker" ac0b1fefbed50e1f99f2bf5d889c1655b85780bbf08f7788101834159557d6ef
[ "$(readlink "$SYS/system/bin/linker")" = /system/bin/bootstrap/linker ]
echo 'ARM32 bootstrap linker and bionic restored from pinned legacy port assets'
