SKIPUNZIP=1
[ "$TARGET_CODENAME" = star2lte ] || return 0
[ "${PORTKIT_TRUST_PROFILE:-false}" = true ] || return 0
type _EXYNOS9810_FINAL_SET_METADATA >/dev/null 2>&1 || return 1
type _EXYNOS9810_SET_METADATA_SAFE >/dev/null 2>&1 || return 1
[ "$(sha256sum "$MODPATH/payload/framework.jar" | cut -d ' ' -f 1)" = 1a1178c9b2220c744be87870234f102738e4cc3fc993ef5ac0a74759b0fdbdc5 ] || return 1
case "$(sha256sum "$WORK_DIR/system/system/framework/framework.jar" | cut -d ' ' -f 1)" in b697cde03be46231e81f551322b14922dcd40fe8d5c7edbe0fdd4bd10884f894|1a1178c9b2220c744be87870234f102738e4cc3fc993ef5ac0a74759b0fdbdc5) ;; *) return 1 ;; esac
[ "$(sha256sum "$MODPATH/payload/services.jar" | cut -d ' ' -f 1)" = 76ab39d967a4952314a37dcea8339efb1d1c9fda06977e8eb3f7156f04caac68 ] || return 1
case "$(sha256sum "$WORK_DIR/system/system/framework/services.jar" | cut -d ' ' -f 1)" in cf488f219e11d5bf7fbd778157f8b4a7ba918759e41b538d2b185026f17ba34a|4dacab1ab03dd19c1498f89de6180234f67ac56fa67d484db0249c94f0977b6f|76ab39d967a4952314a37dcea8339efb1d1c9fda06977e8eb3f7156f04caac68) ;; *) return 1 ;; esac
[ "$(sha256sum "$MODPATH/payload/KnoxGuard.apk" | cut -d ' ' -f 1)" = 68e2a373c5486c5cd250fd24dac3487075395185f97ceed7700524bc8e133db6 ] || return 1
case "$(sha256sum "$WORK_DIR/system/system/priv-app/KnoxGuard/KnoxGuard.apk" | cut -d ' ' -f 1)" in 796ff462944490b4e2c1a568aa2bf3d2b2bc5b505c5a3a4c426cfa3152e06633|68e2a373c5486c5cd250fd24dac3487075395185f97ceed7700524bc8e133db6) ;; *) return 1 ;; esac
cp "$MODPATH/payload/framework.jar" "$WORK_DIR/system/system/framework/framework.jar" || return 1
_EXYNOS9810_FINAL_SET_METADATA system system/system/framework/framework.jar 0 0 644 u:object_r:system_file:s0 || return 1
cp "$MODPATH/payload/services.jar" "$WORK_DIR/system/system/framework/services.jar" || return 1
_EXYNOS9810_FINAL_SET_METADATA system system/system/framework/services.jar 0 0 644 u:object_r:system_file:s0 || return 1
cp "$MODPATH/payload/KnoxGuard.apk" "$WORK_DIR/system/system/priv-app/KnoxGuard/KnoxGuard.apk" || return 1
_EXYNOS9810_FINAL_SET_METADATA system system/system/priv-app/KnoxGuard/KnoxGuard.apk 0 0 644 u:object_r:system_file:s0 || return 1
LOG '- Preserved validated genuine legacy KG frontend pair and hardware Keystore protection'
