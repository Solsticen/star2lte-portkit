#!/sbin/sh
set -eu
[ -x /sbin/twrp ]
[ "$(getprop ro.boot.em.model)" = SM-G965F ]
mountpoint -q /system_root
SRC=/data/local/tmp/portkit-rkp-fabric-fix
SAVE=/cache/portkit-rkp-fabric-before
rf_sha() { sha256sum "$1" | cut -d ' ' -f 1; }
put() {
    cp "$1" "$2.portkit-rf-next" || return 1
    chown 0:0 "$2.portkit-rf-next" || return 1
    chmod 0644 "$2.portkit-rf-next" || return 1
    chcon u:object_r:system_file:s0 "$2.portkit-rf-next" || true
    ls -lZ "$2.portkit-rf-next" | grep -q '[[:space:]]u:object_r:system_file:s0[[:space:]]' || return 1
    [ "$(rf_sha "$1")" = "$(rf_sha "$2.portkit-rf-next")" ] || return 1
    mv "$2.portkit-rf-next" "$2" || return 1
}
[ "$(rf_sha "$SAVE/product-build.prop")" = 9542f9b8235db7008cbd1398fd788dcbdf474a2474d575f7110c06eb8fce0973 ]
case "$(rf_sha "/system_root/product/etc/build.prop")" in 9542f9b8235db7008cbd1398fd788dcbdf474a2474d575f7110c06eb8fce0973|7601f16cd0a8fd1989efb1d1969a804cdd688570869ae418acfac1768a3c4984) ;; *) exit 1 ;; esac
[ "$(rf_sha "$SAVE/fabric_crypto.rc")" = 130d12f9e7ca0871c692f334a72d04a2611ccfd52a7977fded613b5c3698f989 ]
case "$(rf_sha "/system_root/system/etc/init/fabric_crypto.rc")" in 130d12f9e7ca0871c692f334a72d04a2611ccfd52a7977fded613b5c3698f989|8f0f777175a69aac99ea8ae8cec1e7b43687839019d11c9b82947c5a03dc6051) ;; *) exit 1 ;; esac
[ "$(rf_sha "$SAVE/fabric_crypto_manifest.xml")" = 80eb6bcdc6e743c083c57f15737acf0d6c5af9f48d565e9f805f1c9567ac6c9f ]
case "$(rf_sha "/system_root/system/etc/vintf/manifest/fabric_crypto_manifest.xml")" in 80eb6bcdc6e743c083c57f15737acf0d6c5af9f48d565e9f805f1c9567ac6c9f|cb9dc628ca11c1bfd2e7687a1b25c1f34e0f24d01a5fa2ec1b379d47a967915d) ;; *) exit 1 ;; esac
[ "$(rf_sha "$SAVE/FabricCryptoLib.jar")" = d1c0ef04fbc405f3e71af07254b8d6e61d14330caf231d9d59e5a64686b79d4a ]
case "$(rf_sha "/system_root/system/framework/FabricCryptoLib.jar")" in d1c0ef04fbc405f3e71af07254b8d6e61d14330caf231d9d59e5a64686b79d4a|b9acac9b3ca68b05ed177119ddee69218683759bdd1e9a43d9c6732aba56bd16) ;; *) exit 1 ;; esac
mount -o remount,rw /system_root
trap 'sync; mount -o remount,ro /system_root' EXIT
put "$SAVE/product-build.prop" "/system_root/product/etc/build.prop"
[ "$(rf_sha "/system_root/product/etc/build.prop")" = 9542f9b8235db7008cbd1398fd788dcbdf474a2474d575f7110c06eb8fce0973 ]
put "$SAVE/fabric_crypto.rc" "/system_root/system/etc/init/fabric_crypto.rc"
[ "$(rf_sha "/system_root/system/etc/init/fabric_crypto.rc")" = 130d12f9e7ca0871c692f334a72d04a2611ccfd52a7977fded613b5c3698f989 ]
put "$SAVE/fabric_crypto_manifest.xml" "/system_root/system/etc/vintf/manifest/fabric_crypto_manifest.xml"
[ "$(rf_sha "/system_root/system/etc/vintf/manifest/fabric_crypto_manifest.xml")" = 80eb6bcdc6e743c083c57f15737acf0d6c5af9f48d565e9f805f1c9567ac6c9f ]
put "$SAVE/FabricCryptoLib.jar" "/system_root/system/framework/FabricCryptoLib.jar"
[ "$(rf_sha "/system_root/system/framework/FabricCryptoLib.jar")" = d1c0ef04fbc405f3e71af07254b8d6e61d14330caf231d9d59e5a64686b79d4a ]
echo RKP_FABRIC_EXACT_CODE_ROLLBACK_COMPLETE
