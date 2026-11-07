SKIPUNZIP=1
[ "$TARGET_CODENAME" = star2lte ] || return 0
[ "${PORTKIT_TRUST_PROFILE:-false}" = true ] || return 0
type _EXYNOS9810_FINAL_SET_METADATA >/dev/null 2>&1 || return 1
# Genuine ARM32 UI closure, isolated from the ARM64 framework.
[ "$(sha256sum "$MODPATH/payload.tsv" | cut -d ' ' -f 1)" = c4271a7d08b031e34e902f639c3c723372502586920e994ea2d53f7cbb978174 ] || return 1
while IFS='|' read -r UI_NAME UI_HASH; do
    [ ! -e "$WORK_DIR/system/system/lib/native32/$UI_NAME" ] || return 1
    [ "$(sha256sum "$MODPATH/payload/$UI_NAME" | cut -d ' ' -f 1)" = "$UI_HASH" ] || return 1
done < "$MODPATH/payload.tsv"
while IFS='|' read -r UI_NAME UI_HASH; do
    cp "$MODPATH/payload/$UI_NAME" "$WORK_DIR/system/system/lib/native32/$UI_NAME" || return 1
    _EXYNOS9810_FINAL_SET_METADATA system "system/system/lib/native32/$UI_NAME" 0 0 644 u:object_r:system_lib_file:s0 || return 1
done < "$MODPATH/payload.tsv"
LOG '- Restored missing private ARM32 Camera UI dependencies'
unset UI_NAME UI_HASH
