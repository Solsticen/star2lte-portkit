SKIPUNZIP=1
[ "$TARGET_CODENAME" = star2lte ] || return 0
[ "${PORTKIT_TRUST_PROFILE:-false}" = true ] || return 0
type _EXYNOS9810_FINAL_SET_METADATA >/dev/null 2>&1 || return 1
mkdir -p "$WORK_DIR/system/system/etc/portkit" || return 1
_EXYNOS9810_FINAL_SET_METADATA system system/system/etc/portkit 0 0 755 u:object_r:system_file:s0 || return 1
[ "$(sha256sum "$MODPATH/payload/autoblocker-default-off.sh" | cut -d ' ' -f 1)" = d89e77a30286cdbfb4e9cc6d4e3ceddf266e99ad3a0d77ca18ffee51dad2eb8e ] || return 1
if [ -e "$WORK_DIR/system/system/etc/portkit/autoblocker-default-off.sh" ]; then
 [ "$(sha256sum "$WORK_DIR/system/system/etc/portkit/autoblocker-default-off.sh" | cut -d ' ' -f 1)" = d89e77a30286cdbfb4e9cc6d4e3ceddf266e99ad3a0d77ca18ffee51dad2eb8e ] || return 1
fi
cp "$MODPATH/payload/autoblocker-default-off.sh" "$WORK_DIR/system/system/etc/portkit/autoblocker-default-off.sh" || return 1
_EXYNOS9810_FINAL_SET_METADATA system system/system/etc/portkit/autoblocker-default-off.sh 0 0 644 u:object_r:system_file:s0 || return 1
[ "$(sha256sum "$MODPATH/payload/portkit-autoblocker-defaults.rc" | cut -d ' ' -f 1)" = 7e7eea649657399db44305e175b28df6679906f3c7bed53d1b764d67baff7321 ] || return 1
if [ -e "$WORK_DIR/system/system/etc/init/portkit-autoblocker-defaults.rc" ]; then
 [ "$(sha256sum "$WORK_DIR/system/system/etc/init/portkit-autoblocker-defaults.rc" | cut -d ' ' -f 1)" = 7e7eea649657399db44305e175b28df6679906f3c7bed53d1b764d67baff7321 ] || return 1
fi
cp "$MODPATH/payload/portkit-autoblocker-defaults.rc" "$WORK_DIR/system/system/etc/init/portkit-autoblocker-defaults.rc" || return 1
_EXYNOS9810_FINAL_SET_METADATA system system/system/etc/init/portkit-autoblocker-defaults.rc 0 0 644 u:object_r:system_file:s0 || return 1
LOG '- Auto Blocker SetupWizard default OFF; existing selections preserved'
