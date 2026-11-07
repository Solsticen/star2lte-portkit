#!/sbin/sh
set -eu
[ -x /sbin/twrp ]
[ "$(getprop ro.product.device)" = star2lte ]
mountpoint -q /system_root
SYS=/system_root/system
[ "$(sha256sum "$SYS/etc/ld.config.arm.txt" | cut -d ' ' -f 1)" = dc6eb26d450010185a9a38c178314545dd0862de72ee10fb12044c20eb343d15 ]
[ ! -e "$SYS/lib/native32" ]
cp -p "$SYS/etc/ld.config.arm.txt" /cache/portkit-arm32-bridge-before/ld.config.arm.bootstrap.txt
mkdir "$SYS/lib/native32"
for LIB in libc.so libm.so libdl.so libdl_android.so; do
    cp "$SYS/lib/bootstrap/$LIB" "$SYS/lib/native32/$LIB"
    chown 0:0 "$SYS/lib/native32/$LIB"
    chmod 0644 "$SYS/lib/native32/$LIB"
    chcon -v u:object_r:system_lib_file:s0 "$SYS/lib/native32/$LIB"
    [ "$(sha256sum "$SYS/lib/bootstrap/$LIB" | cut -d ' ' -f 1)" = "$(sha256sum "$SYS/lib/native32/$LIB" | cut -d ' ' -f 1)" ]
done
chmod 0755 "$SYS/lib/native32"
chcon -v u:object_r:system_lib_file:s0 "$SYS/lib/native32"
sed -i 's@/system/lib/bootstrap@/system/lib/native32@g' "$SYS/etc/ld.config.arm.txt"
sed -i 's@namespace.system.search.paths = /system/lib$@namespace.system.search.paths = /system/lib/native32:/system/lib@' "$SYS/etc/ld.config.arm.txt"
sed -i 's@namespace.default.search.paths = /system/lib:/system_ext/lib:/product/lib@namespace.default.search.paths = /system/lib/native32:/system/lib:/system_ext/lib:/product/lib@' "$SYS/etc/ld.config.arm.txt"
[ "$(sha256sum "$SYS/etc/ld.config.arm.txt" | cut -d ' ' -f 1)" = 85777c38d54530608fb8ac8361eb0c6fd5fabd57f9170bfed23a39ee3e023f2c ]
chcon -v u:object_r:system_linker_config_file:s0 "$SYS/etc/ld.config.arm.txt"
cp /cache/portkit-boot-log-wrapper "$SYS/bin/portkit-boot-log-wrapper"
chmod 0755 "$SYS/bin/portkit-boot-log-wrapper"
chown 0:2000 "$SYS/bin/portkit-boot-log-wrapper"
chcon -v u:object_r:shell_exec:s0 "$SYS/bin/portkit-boot-log-wrapper"
cp /cache/portkit-boot-logcat.rc "$SYS/etc/init/portkit-boot-logcat.rc"
chown 0:0 "$SYS/etc/init/portkit-boot-logcat.rc"
chmod 0644 "$SYS/etc/init/portkit-boot-logcat.rc"
chcon -v u:object_r:system_file:s0 "$SYS/etc/init/portkit-boot-logcat.rc"
ls -lZ "$SYS/lib/native32"
sha256sum "$SYS/etc/ld.config.arm.txt" "$SYS/bin/portkit-boot-log-wrapper"
sync
