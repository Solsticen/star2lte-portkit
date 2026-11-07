#!/sbin/sh
set -eu
[ -x /sbin/twrp ]
[ "$(getprop ro.product.device)" = star2lte ]
mountpoint -q /system_root
SYS=/system_root/system
[ "$(sha256sum "$SYS/etc/ld.config.arm.txt" | cut -d ' ' -f 1)" = a50c3e9226befe495bf66f3a76f11ea8da199ad2718f0eb33107da5c739f2023 ]
cp -p "$SYS/etc/ld.config.arm.txt" /cache/portkit-arm32-bridge-before/ld.config.arm.native32-cpp.txt
for PAIR in \
    libbinder.so:c7479d767019b863653359578aaeea1aca214267319c53b393d5f92b244f0cf7 \
    libutils.so:b8bfdaabbef773476d512d44d14ce6d20577edabbbebd8701df324056ac319a6 \
    libcutils.so:e35cd5b08e4d894bace2fbee218b1cdc5ae2beaa3ca35727c2f817b4480b0f51 \
    libbase.so:133cc10b5866e1eda762c16439171b34bcdc0bc4ca607626c88fa0fe79f280e1 \
    libprocessgroup.so:aff8b710df79bd71b8eca221349a0c266da77a2eb5831aff55c7c236eee2afec \
    libapexsupport.so:fefae2f15325b7a7966023719e1bdf5f8d60e5d0147bae90fc04a7f936f722ee; do
    LIB=${PAIR%:*}
    HASH=${PAIR##*:}
    [ "$(sha256sum "/cache/portkit-arm32-bridge-files/$LIB" | cut -d ' ' -f 1)" = "$HASH" ]
    [ ! -e "$SYS/lib/native32/$LIB" ]
    cp "/cache/portkit-arm32-bridge-files/$LIB" "$SYS/lib/native32/$LIB"
    chown 0:0 "$SYS/lib/native32/$LIB"
    chmod 0644 "$SYS/lib/native32/$LIB"
    chcon -v u:object_r:system_lib_file:s0 "$SYS/lib/native32/$LIB"
    [ "$(sha256sum "$SYS/lib/native32/$LIB" | cut -d ' ' -f 1)" = "$HASH" ]
done
sed -i 's@namespace.system.link.vndk.shared_libs = .*@namespace.system.link.vndk.shared_libs = libhidlbase.so:libhardware.so@' "$SYS/etc/ld.config.arm.txt"
chcon -v u:object_r:system_linker_config_file:s0 "$SYS/etc/ld.config.arm.txt"
sha256sum "$SYS/etc/ld.config.arm.txt"
sync
