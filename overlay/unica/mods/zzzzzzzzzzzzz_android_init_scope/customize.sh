SKIPUNZIP=1
[ "$TARGET_CODENAME" = star2lte ] || return 0
[ "${PORTKIT_TRUST_PROFILE:-false}" = true ] || return 0
type _EXYNOS9810_SET_PROP_ALL >/dev/null 2>&1 || return 1
type _EXYNOS9810_FINAL_SET_METADATA >/dev/null 2>&1 || return 1
# Match property precedence across SYSTEM and VENDOR. Root ADB's su domain
# is not functional under the current user policy; default to normal shell ADB.
_EXYNOS9810_SET_PROP_ALL ro.secure 1 || return 1
_EXYNOS9810_SET_PROP_ALL service.adb.root 0 || return 1
RECOVERY_RC="$WORK_DIR/vendor/etc/init/init.recovery.samsungexynos9810.rc"
RECOVERY_SAVE="$WORK_DIR/vendor/etc/portkit/recovery-init/init.recovery.samsungexynos9810.rc"
if [ -f "$RECOVERY_RC" ]; then
    [ ! -e "$RECOVERY_SAVE" ] || return 1
    # Actual init parses every regular file here, regardless of extension.
    # Preserve this asset outside all directories parsed during normal boot.
    mkdir -p "$(dirname "$RECOVERY_SAVE")" || return 1
    mv "$RECOVERY_RC" "$RECOVERY_SAVE" || return 1
    _EXYNOS9810_FINAL_SET_METADATA vendor vendor/etc/portkit 0 0 755 u:object_r:vendor_configs_file:s0 || return 1
    _EXYNOS9810_FINAL_SET_METADATA vendor vendor/etc/portkit/recovery-init 0 0 755 u:object_r:vendor_configs_file:s0 || return 1
    _EXYNOS9810_FINAL_SET_METADATA vendor vendor/etc/portkit/recovery-init/init.recovery.samsungexynos9810.rc 0 0 644 u:object_r:vendor_configs_file:s0 || return 1
fi
_EXYNOS9810_FINAL_SET_METADATA vendor vendor/build.prop 0 0 644 u:object_r:vendor_file:s0 || return 1
LOG '- Scoped recovery init outside normal Android and aligned ADB privilege defaults'
unset RECOVERY_RC RECOVERY_SAVE
