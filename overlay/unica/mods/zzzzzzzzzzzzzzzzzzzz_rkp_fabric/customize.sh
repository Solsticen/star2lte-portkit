SKIPUNZIP=1
[ "$TARGET_CODENAME" = star2lte ] || return 0
[ "${PORTKIT_TRUST_PROFILE:-false}" = true ] || return 0
type _EXYNOS9810_FINAL_SET_METADATA >/dev/null 2>&1 || return 1
# Select genuine factory fallback when this target cannot provide RKP.
python3 - "$WORK_DIR/system/product/etc/build.prop" <<'PY' || return 1
from pathlib import Path
import re, sys
p = Path(sys.argv[1])
s = p.read_text()
s, n = re.subn(r'^remote_provisioning\.tee\.rkp_only=(?:1|true|0|false)$', 'remote_provisioning.tee.rkp_only=false', s, flags=re.M)
assert n == 1, 'Expected one RKP-only configuration'
p.write_text(s)
PY
_EXYNOS9810_FINAL_SET_METADATA system system/product/etc/build.prop 0 0 644 u:object_r:system_file:s0 || return 1
[ "$(sha256sum "$MODPATH/payload/fabric_crypto.rc" | cut -d ' ' -f 1)" = 8f0f777175a69aac99ea8ae8cec1e7b43687839019d11c9b82947c5a03dc6051 ] || return 1
case "$(sha256sum "$WORK_DIR/system/system/etc/init/fabric_crypto.rc" | cut -d ' ' -f 1)" in 130d12f9e7ca0871c692f334a72d04a2611ccfd52a7977fded613b5c3698f989|8f0f777175a69aac99ea8ae8cec1e7b43687839019d11c9b82947c5a03dc6051) ;; *) return 1 ;; esac
[ "$(sha256sum "$MODPATH/payload/fabric_crypto_manifest.xml" | cut -d ' ' -f 1)" = cb9dc628ca11c1bfd2e7687a1b25c1f34e0f24d01a5fa2ec1b379d47a967915d ] || return 1
case "$(sha256sum "$WORK_DIR/system/system/etc/vintf/manifest/fabric_crypto_manifest.xml" | cut -d ' ' -f 1)" in 80eb6bcdc6e743c083c57f15737acf0d6c5af9f48d565e9f805f1c9567ac6c9f|cb9dc628ca11c1bfd2e7687a1b25c1f34e0f24d01a5fa2ec1b379d47a967915d) ;; *) return 1 ;; esac
[ "$(sha256sum "$MODPATH/payload/FabricCryptoLib.jar" | cut -d ' ' -f 1)" = b9acac9b3ca68b05ed177119ddee69218683759bdd1e9a43d9c6732aba56bd16 ] || return 1
case "$(sha256sum "$WORK_DIR/system/system/framework/FabricCryptoLib.jar" | cut -d ' ' -f 1)" in d1c0ef04fbc405f3e71af07254b8d6e61d14330caf231d9d59e5a64686b79d4a|b9acac9b3ca68b05ed177119ddee69218683759bdd1e9a43d9c6732aba56bd16) ;; *) return 1 ;; esac
cp "$MODPATH/payload/fabric_crypto.rc" "$WORK_DIR/system/system/etc/init/fabric_crypto.rc" || return 1
_EXYNOS9810_FINAL_SET_METADATA system system/system/etc/init/fabric_crypto.rc 0 0 644 u:object_r:system_file:s0 || return 1
cp "$MODPATH/payload/fabric_crypto_manifest.xml" "$WORK_DIR/system/system/etc/vintf/manifest/fabric_crypto_manifest.xml" || return 1
_EXYNOS9810_FINAL_SET_METADATA system system/system/etc/vintf/manifest/fabric_crypto_manifest.xml 0 0 644 u:object_r:system_file:s0 || return 1
cp "$MODPATH/payload/FabricCryptoLib.jar" "$WORK_DIR/system/system/framework/FabricCryptoLib.jar" || return 1
_EXYNOS9810_FINAL_SET_METADATA system system/system/framework/FabricCryptoLib.jar 0 0 644 u:object_r:system_file:s0 || return 1
LOG '- Enabled genuine factory attestation fallback; Fabric backend explicitly unavailable on S9+'
