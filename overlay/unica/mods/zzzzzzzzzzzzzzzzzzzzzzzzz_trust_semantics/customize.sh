SKIPUNZIP=1
[ "$TARGET_CODENAME" = star2lte ] || return 0
[ "${PORTKIT_TRUST_PROFILE:-false}" = true ] || return 0
type _EXYNOS9810_FINAL_SET_METADATA >/dev/null 2>&1 || return 1

SERVICES_OLD=dc4ae1a9fad2952502d864a4b34b162e62b8404c87bf9b04de91a97c8f6c3d4f
SERVICES_INTERMEDIATE=31051c21b70919d9f6a0d885fba012625683f9747a817303fb6f17ffdb78b476
SERVICES_V2=30abe33c535199d27b05f616ccdab8d0fcda771b1092b1ddb7ea06f427dd989a
SERVICES_V3=a253e5d3182c36611292ded64e12b30177dd41afa96ff5bba348955c562b6a20
SERVICES_NEW=3fbc61950b2478e61b00bfba73f21501e0a080bf8e2dcd5ae0b3e14d601daae8
PERMISSION_APEX=b24c2bb84743c16a9f7db8fddf6061262c6d9c97a481827a8813889a1ad32965
RC_NEW=4b6953de3ee609c6bcdda5d7349b90c0e800d3d24e8c79b0ba5b163789748247

[ "$(sha256sum "$MODPATH/payload/system__framework__services.jar" | cut -d ' ' -f 1)" = "$SERVICES_NEW" ] || return 1
[ "$(sha256sum "$MODPATH/payload/system__etc__init__portkit-sf-cpuset.rc" | cut -d ' ' -f 1)" = "$RC_NEW" ] || return 1

CURRENT_SERVICES=$(sha256sum "$WORK_DIR/system/system/framework/services.jar" | cut -d ' ' -f 1) || return 1
CURRENT_PERMISSION_APEX=$(sha256sum "$WORK_DIR/system/system/apex/com.google.android.permission_compressed.apex" | cut -d ' ' -f 1) || return 1
[ "$CURRENT_PERMISSION_APEX" = "$PERMISSION_APEX" ] || return 1
case "$CURRENT_SERVICES" in
  "$SERVICES_OLD"|"$SERVICES_INTERMEDIATE"|"$SERVICES_V2"|"$SERVICES_V3"|"$SERVICES_NEW") ;;
  *) return 1 ;;
esac

mkdir -p "$WORK_DIR/system/system/framework" "$WORK_DIR/system/system/etc/init" || return 1
cp "$MODPATH/payload/system__framework__services.jar" "$WORK_DIR/system/system/framework/services.jar" || return 1
cp "$MODPATH/payload/system__etc__init__portkit-sf-cpuset.rc" "$WORK_DIR/system/system/etc/init/portkit-sf-cpuset.rc" || return 1

_EXYNOS9810_FINAL_SET_METADATA system system/system/framework/services.jar 0 0 644 u:object_r:system_file:s0 || return 1
_EXYNOS9810_FINAL_SET_METADATA system system/system/etc/init/portkit-sf-cpuset.rc 0 0 644 u:object_r:system_file:s0 || return 1

LOG '- Trust semantics: real fs-verity capability gate; filesystem-aware inode monitor; dedicated SurfaceFlinger GPIS cpuset'
