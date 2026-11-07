#!/sbin/sh
set -eu
[ -x /sbin/twrp ]
[ "$(getprop ro.boot.em.model)" = SM-G965F ]
mountpoint -q /system_root
SAVE=/cache/portkit-kg-compat-v2-before
kg_sha() { sha256sum "$1" | cut -d ' ' -f 1; }
[ "$(kg_sha "$SAVE/framework.jar")" = b697cde03be46231e81f551322b14922dcd40fe8d5c7edbe0fdd4bd10884f894 ]
[ "$(kg_sha "$SAVE/services.jar")" = 4dacab1ab03dd19c1498f89de6180234f67ac56fa67d484db0249c94f0977b6f ]
[ "$(kg_sha "$SAVE/KnoxGuard.apk")" = 796ff462944490b4e2c1a568aa2bf3d2b2bc5b505c5a3a4c426cfa3152e06633 ]
put() {
    cp "$1" "$2.portkit-rollback"
    chown 0:0 "$2.portkit-rollback"
    chmod 0644 "$2.portkit-rollback"
    chcon u:object_r:system_file:s0 "$2.portkit-rollback" || true
    ls -lZ "$2.portkit-rollback" | grep -q '[[:space:]]u:object_r:system_file:s0[[:space:]]'
    [ "$(kg_sha "$1")" = "$(kg_sha "$2.portkit-rollback")" ]
    mv "$2.portkit-rollback" "$2"
}
mount -o remount,rw /system_root
trap 'sync; mount -o remount,ro /system_root' EXIT
put "$SAVE/framework.jar" /system_root/system/framework/framework.jar
put "$SAVE/services.jar" /system_root/system/framework/services.jar
put "$SAVE/KnoxGuard.apk" /system_root/system/priv-app/KnoxGuard/KnoxGuard.apk
echo KG_COMPAT_CODE_ROLLBACK_COMPLETE_APP_DATA_PRESERVED
