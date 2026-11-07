SKIPUNZIP=1
[ "$TARGET_CODENAME" = star2lte ] || return 0
[ "${PORTKIT_TRUST_PROFILE:-false}" = true ] || return 0
type _EXYNOS9810_FINAL_SET_METADATA >/dev/null 2>&1 || return 1

NATIVE32_SOURCE="$SRC_DIR/unica/patches/exynos9810_device_stack/embedded/exynos9810_legacy_port/device_port/patches/general_fixes/system"
NATIVE32_TARGET="$WORK_DIR/system/system"
for PAIR in \
    bin/bootstrap/linker:ac0b1fefbed50e1f99f2bf5d889c1655b85780bbf08f7788101834159557d6ef \
    lib/bootstrap/libc.so:9322d890bce3ab5c300fc371065ac8c0a5d92a1409ed5afb379fa29f65aa072d \
    lib/bootstrap/libm.so:a3bdd22b2633a573bbd28fee0b35bad777b732beb6f03de583b54fe6c23654ae \
    lib/bootstrap/libdl.so:9c4c4d5c4bfea8e1a61c3d5b9cb52718e575c35094ee4c6cdb86c9cf108283e9 \
    lib/bootstrap/libdl_android.so:9f1968a8ed7cc261194d42a137c5f1a04d663412354a566c7b73ab42c6b2617c \
    lib/libbinder_ndk.so:fa800a12021913f91bae345b278519d45a5e70b725ec2b41efa59a7970d931b1 \
    lib/liblog.so:0e673b8b3adc40a970b3a97404362b62552a2bcfe0141fbe433748e581d03c7c \
    lib/libsync.so:d84621e3e9486b0628d30c619b41121e34a9352bbfa9066ac6aacf97a399ab97 \
    lib/libz.so:7351d0421706a3f81f6e4f5c2618b45064b864667a53c476a1ca899101888222 \
    lib/libvndksupport.so:59143d35b9661e06e8495e2bffa28d0b97b20bf314ff93c287a7c66aad0c0af8 \
    lib/libcgrouprc.so:7c8629c3dc96578cb05ec6070a9af68f403918202e50fc77db09d6de20750f69; do
    REL=${PAIR%:*}
    HASH=${PAIR##*:}
    [ -f "$NATIVE32_SOURCE/$REL" ] || return 1
    [ "$(sha256sum "$NATIVE32_SOURCE/$REL" | cut -d ' ' -f 1)" = "$HASH" ] || {
        LOGE "Pinned ARM32 native asset mismatch: $REL"
        return 1
    }
    mkdir -p "$(dirname "$NATIVE32_TARGET/$REL")"
    cp -f "$NATIVE32_SOURCE/$REL" "$NATIVE32_TARGET/$REL" || return 1
    case "$REL" in
        bin/*) MODE=755; GROUP=2000; LABEL=u:object_r:system_linker_exec:s0 ;;
        lib/bootstrap/*) MODE=644; GROUP=0; LABEL=u:object_r:system_bootstrap_lib_file:s0 ;;
        lib/*) MODE=644; GROUP=0; LABEL=u:object_r:system_lib_file:s0 ;;
    esac
    _EXYNOS9810_FINAL_SET_METADATA system "system/$REL" 0 "$GROUP" "$MODE" "$LABEL" || return 1
done
_EXYNOS9810_FINAL_SET_METADATA system system/lib/bootstrap 0 0 755 u:object_r:system_bootstrap_lib_file:s0 || return 1
mkdir -p "$NATIVE32_TARGET/lib/native32" || return 1
for LIB in libc.so libm.so libdl.so libdl_android.so; do
    cp -f "$NATIVE32_TARGET/lib/bootstrap/$LIB" "$NATIVE32_TARGET/lib/native32/$LIB" || return 1
    _EXYNOS9810_FINAL_SET_METADATA system "system/lib/native32/$LIB" 0 0 644 u:object_r:system_lib_file:s0 || return 1
done
_EXYNOS9810_FINAL_SET_METADATA system system/lib/native32 0 0 755 u:object_r:system_lib_file:s0 || return 1
for PAIR in \
    libc++.so:ccae173dac98d83bca0841db3f47f4cc120b7d266822adf19f0e78c527606214 \
    libbinder.so:c7479d767019b863653359578aaeea1aca214267319c53b393d5f92b244f0cf7 \
    libutils.so:b8bfdaabbef773476d512d44d14ce6d20577edabbbebd8701df324056ac319a6 \
    libcutils.so:e35cd5b08e4d894bace2fbee218b1cdc5ae2beaa3ca35727c2f817b4480b0f51 \
    libbase.so:133cc10b5866e1eda762c16439171b34bcdc0bc4ca607626c88fa0fe79f280e1 \
    libprocessgroup.so:aff8b710df79bd71b8eca221349a0c266da77a2eb5831aff55c7c236eee2afec \
    libapexsupport.so:fefae2f15325b7a7966023719e1bdf5f8d60e5d0147bae90fc04a7f936f722ee; do
    LIB=${PAIR%:*}
    HASH=${PAIR##*:}
    [ "$(sha256sum "$NATIVE32_SOURCE/lib/$LIB" | cut -d ' ' -f 1)" = "$HASH" ] || return 1
    cp -f "$NATIVE32_SOURCE/lib/$LIB" "$NATIVE32_TARGET/lib/native32/$LIB" || return 1
    _EXYNOS9810_FINAL_SET_METADATA system "system/lib/native32/$LIB" 0 0 644 u:object_r:system_lib_file:s0 || return 1
done
ln -sfn /system/bin/bootstrap/linker "$NATIVE32_TARGET/bin/linker" || return 1
_EXYNOS9810_FINAL_SET_METADATA system system/bin/linker 0 0 755 u:object_r:system_linker_exec:s0 || return 1
cp "$MODPATH/ld.config.arm.txt" "$NATIVE32_TARGET/etc/ld.config.arm.txt" || return 1
[ "$(sha256sum "$NATIVE32_TARGET/etc/ld.config.arm.txt" | cut -d ' ' -f 1)" = ccd73f8bd61854bae47871a029b8ad1bbf0727726561934b1a555c940f2b4b5a ] || return 1
_EXYNOS9810_FINAL_SET_METADATA system system/etc/ld.config.arm.txt 0 0 644 u:object_r:system_linker_config_file:s0 || return 1
NATIVE32_VINTF=android.hardware.soundtrigger@2.0-star2lte.xml
[ "$(sha256sum "$MODPATH/$NATIVE32_VINTF" | cut -d ' ' -f 1)" = 8fc62321f8097bfedd291d54e58411a3cf4891f2f87f4e49d8ee642358146b69 ] || return 1
mkdir -p "$WORK_DIR/vendor/etc/vintf/manifest" || return 1
cp -f "$MODPATH/$NATIVE32_VINTF" "$WORK_DIR/vendor/etc/vintf/manifest/$NATIVE32_VINTF" || return 1
_EXYNOS9810_FINAL_SET_METADATA vendor "vendor/etc/vintf/manifest/$NATIVE32_VINTF" 0 0 644 u:object_r:vendor_configs_file:s0 || return 1
SET_PROP vendor ro.zygote zygote64
LOG "- Restored pinned native ARM32 bootstrap and HAL bridge; app zygote remains ARM64"
unset NATIVE32_SOURCE NATIVE32_TARGET PAIR REL HASH MODE GROUP LABEL LIB NATIVE32_VINTF
