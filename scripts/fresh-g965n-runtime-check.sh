#!/system/bin/sh
# Read-only acceptance capture; run once after first boot and once after reboot.
set -u
out="$1"
mkdir -p "$out"
{
    date '+%F %T %z'
    cat /proc/uptime
    id
    getenforce
    uname -a
    for p in ro.boot.em.model ro.bootloader ro.boot.revision ro.product.model ro.product.name ro.product.device ro.product.vendor.model ro.product.odm.model ro.build.fingerprint ro.vendor.build.fingerprint ro.build.version.release ro.build.version.sdk ro.build.version.security_patch ro.build.version.oneui ro.build.type ro.adb.secure ro.debuggable sys.boot_completed sys.usb.config sys.usb.state persist.sys.usb.config; do
        echo "$p=$(getprop "$p")"
    done
    echo "auto_blocker=$(settings get system rampart_suw_main_on)"
    echo "adb_enabled=$(settings get global adb_enabled)"
    echo "setup_complete=$(settings get secure user_setup_complete)"
    echo "provisioned=$(settings get global device_provisioned)"
    for name in system_server surfaceflinger audioserver cameraserver media.codec netd vold keystore2; do
        echo "$name=$(pidof "$name")"
    done
    dumpsys battery
    cmd package resolve-activity --brief -a android.intent.action.MAIN -c android.intent.category.HOME
    pm list features
    getprop | grep '^\[init.svc.'
} >"$out/state.txt" 2>&1
dumpsys -t 10 power >"$out/power.txt" 2>&1
logcat -d -b crash -v threadtime >"$out/crash.txt" 2>&1
logcat -d -b all -v threadtime >"$out/logcat.txt" 2>&1
echo CAPTURE_COMPLETE >"$out/done"
