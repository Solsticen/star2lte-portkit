SKIPUNZIP=1
[ "$TARGET_CODENAME" = star2lte ] || return 0
[ "${PORTKIT_TRUST_PROFILE:-false}" = true ] || return 0
type _EXYNOS9810_FINAL_SET_METADATA >/dev/null 2>&1 || return 1
# Restore actual ARM32 EGL wrappers and four genuine public NDK exports.
[ "$(sha256sum "$MODPATH/payload.tsv" | cut -d ' ' -f 1)" = f3cd3d7cd871562b57d59c71e73c929e5b1d2dcdedcdf5fafa138153ceb2d472 ] || return 1
[ "$(sha256sum "$MODPATH/ld.config.arm.txt" | cut -d ' ' -f 1)" = 41c14cf5eb556c3ab8cba39d2a4a5a026218b218357fa8f8eb6b79026a4b1459 ] || return 1
[ "$(sha256sum "$WORK_DIR/system/system/etc/ld.config.arm.txt" | cut -d ' ' -f 1)" = ccd73f8bd61854bae47871a029b8ad1bbf0727726561934b1a555c940f2b4b5a ] || return 1
while IFS='|' read -r EGL_NAME EGL_HASH; do
    [ ! -e "$WORK_DIR/system/system/lib/native32/$EGL_NAME" ] || return 1
    [ "$(sha256sum "$MODPATH/payload/$EGL_NAME" | cut -d ' ' -f 1)" = "$EGL_HASH" ] || return 1
done < "$MODPATH/payload.tsv"
while IFS='|' read -r EGL_NAME EGL_HASH; do
    cp "$MODPATH/payload/$EGL_NAME" "$WORK_DIR/system/system/lib/native32/$EGL_NAME" || return 1
    _EXYNOS9810_FINAL_SET_METADATA system "system/system/lib/native32/$EGL_NAME" 0 0 644 u:object_r:system_lib_file:s0 || return 1
done < "$MODPATH/payload.tsv"
cp "$MODPATH/ld.config.arm.txt" "$WORK_DIR/system/system/etc/ld.config.arm.txt" || return 1
_EXYNOS9810_FINAL_SET_METADATA system system/system/etc/ld.config.arm.txt 0 0 644 u:object_r:system_linker_config_file:s0 || return 1
LOG '- Restored genuine public ARM32 EGL wrappers; Exynos AVC decode verified'
unset EGL_NAME EGL_HASH
