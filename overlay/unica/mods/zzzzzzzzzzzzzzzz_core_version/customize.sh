SKIPUNZIP=1
[ "$TARGET_CODENAME" = star2lte ] || return 0
[ "${PORTKIT_TRUST_PROFILE:-false}" = true ] || return 0
CORE_VERSION="$(GET_PROP "$FW_DIR/SM-S731B_EUX/system/system/build.prop" ro.build.version.oneui)"
[ "$CORE_VERSION" = 80000 ] || return 1
[ "$(GET_PROP system ro.build.version.sem)" = 3601 ] || return 1
[ "$(GET_PROP system ro.build.version.sep)" = 170000 ] || return 1
# The installed core determines framework API version, including Camera's enum.
SET_PROP system ro.build.version.oneui "$CORE_VERSION" || return 1
LOG '- Matched One UI version to the genuine S25 FE core'
unset CORE_VERSION
