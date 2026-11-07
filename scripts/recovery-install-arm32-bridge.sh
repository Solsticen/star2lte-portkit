#!/sbin/sh
set -eu
SYS=/system_root/system
SRC=/cache/portkit-arm32-bridge-files
BACKUP=/cache/portkit-arm32-bridge-before
OLD=b706f309b25089361efb6a52a36feee289ce0ce282216ee95cb3f8d81a36d41f
NEW=dc6eb26d450010185a9a38c178314545dd0862de72ee10fb12044c20eb343d15
check() { [ "$(sha256sum "$1" | cut -d ' ' -f 1)" = "$2" ]; }
[ "$(getprop ro.product.device)" = star2lte ]
[ -x /sbin/twrp ]
mountpoint -q /system_root
check /cache/portkit-ld.config.arm.bridge.txt "$NEW"
check "$SYS/bin/init" 1d84c4adb9e447596f63d93fc36cb57606d98d62518a9ae6b11bbabd55e5fabf
[ "$(head -c 38973456 /dev/block/platform/11120000.ufs/by-name/BOOT | sha256sum | cut -d ' ' -f 1)" = 0d206a2a6492661497e133acbeb38e6df1d68ac9887b8ba3dd937ab7cd6c42c3 ]
CURRENT=$(sha256sum "$SYS/etc/ld.config.arm.txt" | cut -d ' ' -f 1)
[ "$CURRENT" = "$OLD" ] || [ "$CURRENT" = "$NEW" ]
mkdir -p "$BACKUP"
if [ ! -f "$BACKUP/ld.config.arm.txt" ]; then
    [ "$CURRENT" = "$OLD" ]
    cp -p "$SYS/etc/ld.config.arm.txt" "$BACKUP/ld.config.arm.txt"
fi
check "$BACKUP/ld.config.arm.txt" "$OLD"
for pair in \
    libbinder_ndk.so:fa800a12021913f91bae345b278519d45a5e70b725ec2b41efa59a7970d931b1 \
    liblog.so:0e673b8b3adc40a970b3a97404362b62552a2bcfe0141fbe433748e581d03c7c \
    libsync.so:d84621e3e9486b0628d30c619b41121e34a9352bbfa9066ac6aacf97a399ab97 \
    libz.so:7351d0421706a3f81f6e4f5c2618b45064b864667a53c476a1ca899101888222 \
    libvndksupport.so:59143d35b9661e06e8495e2bffa28d0b97b20bf314ff93c287a7c66aad0c0af8 \
    libcgrouprc.so:7c8629c3dc96578cb05ec6070a9af68f403918202e50fc77db09d6de20750f69; do
    name=${pair%:*}
    hash=${pair##*:}
    check "$SRC/$name" "$hash"
    [ ! -e "$SYS/lib/$name" ] && [ ! -L "$SYS/lib/$name" ] || check "$SYS/lib/$name" "$hash"
    cp "$SRC/$name" "$SYS/lib/$name"
    chown 0:0 "$SYS/lib/$name"
    chmod 0644 "$SYS/lib/$name"
    chcon -v u:object_r:system_lib_file:s0 "$SYS/lib/$name"
    ls -lZ "$SYS/lib/$name" | grep -q 'u:object_r:system_lib_file:s0'
    check "$SYS/lib/$name" "$hash"
    echo "$name $hash" >> "$BACKUP/added-libraries.txt"
done
cp /cache/portkit-ld.config.arm.bridge.txt "$SYS/etc/ld.config.arm.txt"
chown 0:0 "$SYS/etc/ld.config.arm.txt"
chmod 0644 "$SYS/etc/ld.config.arm.txt"
chcon -v u:object_r:system_linker_config_file:s0 "$SYS/etc/ld.config.arm.txt"
ls -lZ "$SYS/etc/ld.config.arm.txt" | grep -q 'u:object_r:system_linker_config_file:s0'
for name in libc.so libm.so libdl.so libdl_android.so; do
    chcon -v u:object_r:system_bootstrap_lib_file:s0 "$SYS/lib/bootstrap/$name"
done
chcon -v u:object_r:system_bootstrap_lib_file:s0 "$SYS/lib/bootstrap"
sync
check "$SYS/etc/ld.config.arm.txt" "$NEW"
echo 'Six ARM32 native bridge libraries and namespace links installed, hashes verified'
