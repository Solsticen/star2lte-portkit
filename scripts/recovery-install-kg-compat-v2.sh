#!/sbin/sh
set -eu
[ -x /sbin/twrp ]
[ "$(getprop ro.boot.em.model)" = SM-G965F ]
mountpoint -q /system_root
SRC=/data/local/tmp/portkit-kg-compat-v2
SAVE=/cache/portkit-kg-compat-v2-before
FW=/system_root/system/framework/framework.jar
SV=/system_root/system/framework/services.jar
APK=/system_root/system/priv-app/KnoxGuard/KnoxGuard.apk
kg_sha() { sha256sum "$1" | cut -d ' ' -f 1; }
[ "$(kg_sha "$FW")" = b697cde03be46231e81f551322b14922dcd40fe8d5c7edbe0fdd4bd10884f894 ]
[ "$(kg_sha "$SV")" = 4dacab1ab03dd19c1498f89de6180234f67ac56fa67d484db0249c94f0977b6f ]
[ "$(kg_sha "$APK")" = 796ff462944490b4e2c1a568aa2bf3d2b2bc5b505c5a3a4c426cfa3152e06633 ]
[ "$(kg_sha "$SAVE/framework.jar")" = "$(kg_sha "$FW")" ]
[ "$(kg_sha "$SAVE/services.jar")" = "$(kg_sha "$SV")" ]
[ "$(kg_sha "$SAVE/KnoxGuard.apk")" = "$(kg_sha "$APK")" ]
[ -s "$SAVE/kg-app-data-inspection-backup.tar.gz" ]
[ "$(kg_sha "$SRC/framework.jar")" = 1a1178c9b2220c744be87870234f102738e4cc3fc993ef5ac0a74759b0fdbdc5 ]
[ "$(kg_sha "$SRC/services.jar")" = 76ab39d967a4952314a37dcea8339efb1d1c9fda06977e8eb3f7156f04caac68 ]
[ "$(kg_sha "$SRC/KnoxGuard.apk")" = 68e2a373c5486c5cd250fd24dac3487075395185f97ceed7700524bc8e133db6 ]
if [ "${1:-}" = --check ]; then
    echo KG_COMPAT_V2_PREINSTALL_HASH_AND_BACKUP_CHECK_PASS
    exit 0
fi
put() {
    cp "$1" "$2.portkit-next" || return 1
    chown 0:0 "$2.portkit-next" || return 1
    chmod 0644 "$2.portkit-next" || return 1
    # Recovery chcon returned1 even with the required label present.
    # Read the actual file label before accepting or renaming the staged file.
    chcon u:object_r:system_file:s0 "$2.portkit-next" || true
    ls -lZ "$2.portkit-next" | grep -q '[[:space:]]u:object_r:system_file:s0[[:space:]]' || return 1
    [ "$(kg_sha "$1")" = "$(kg_sha "$2.portkit-next")" ] || return 1
    mv "$2.portkit-next" "$2" || return 1
}
done_ok=0
finish() {
    result=$?
    trap - EXIT
    set +e
    restore_failed=0
    if [ "$done_ok" != 1 ]; then
        echo KG_INSTALL_FAILED_RESTORING_CODE_FILES
        put "$SAVE/framework.jar" "$FW" || restore_failed=1
        put "$SAVE/services.jar" "$SV" || restore_failed=1
        put "$SAVE/KnoxGuard.apk" "$APK" || restore_failed=1
    fi
    sync
    mount -o remount,ro /system_root || restore_failed=1
    [ "$restore_failed" = 0 ] || result=1
    exit "$result"
}
mount -o remount,rw /system_root
trap finish EXIT
put "$SRC/framework.jar" "$FW"
put "$SRC/services.jar" "$SV"
put "$SRC/KnoxGuard.apk" "$APK"
[ "$(kg_sha "$FW")" = 1a1178c9b2220c744be87870234f102738e4cc3fc993ef5ac0a74759b0fdbdc5 ]
[ "$(kg_sha "$SV")" = 76ab39d967a4952314a37dcea8339efb1d1c9fda06977e8eb3f7156f04caac68 ]
[ "$(kg_sha "$APK")" = 68e2a373c5486c5cd250fd24dac3487075395185f97ceed7700524bc8e133db6 ]
done_ok=1
echo KG_COMPAT_V2_PAIRED_CODE_INSTALLED_RUNTIME_UNVERIFIED
