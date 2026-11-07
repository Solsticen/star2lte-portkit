#!/system/bin/sh
for trial in $(seq 1 90); do
 if timeout 2 cmd package list packages >/dev/null 2>&1; then break; fi
 sleep 1
done
timeout 4 pm disable-user --user 0 com.samsung.sec.android.teegris.tui_service >/dev/null 2>&1 || true
timeout 4 am force-stop --user 0 com.samsung.sec.android.teegris.tui_service >/dev/null 2>&1 || true
timeout 4 pm disable-user --user 0 com.sec.imsservice >/dev/null 2>&1 || true
timeout 8 pm uninstall -k --user 0 com.sec.imsservice > /data/local/tmp/portkit-ims-user-uninstall.txt 2>&1 || true
timeout 4 pm disable-user --user 0 com.sec.imslogger >/dev/null 2>&1 || true
timeout 4 am force-stop --user 0 com.sec.imslogger >/dev/null 2>&1 || true
timeout 4 pm disable-user --user 0 com.samsung.advp.imssettings >/dev/null 2>&1 || true
timeout 4 am force-stop --user 0 com.samsung.advp.imssettings >/dev/null 2>&1 || true
timeout 4 pm disable-user --user 0 com.samsung.knox.securefolder >/dev/null 2>&1 || true
timeout 4 am force-stop --user 0 com.samsung.knox.securefolder >/dev/null 2>&1 || true
timeout 4 pm disable-user --user 0 com.skms.android.agent >/dev/null 2>&1 || true
timeout 4 am force-stop --user 0 com.skms.android.agent >/dev/null 2>&1 || true
timeout 4 pm disable-user --user 0 com.samsung.android.knox.mpos >/dev/null 2>&1 || true
timeout 4 am force-stop --user 0 com.samsung.android.knox.mpos >/dev/null 2>&1 || true
timeout 4 pm disable-user --user 0 com.sec.tasmanager >/dev/null 2>&1 || true
timeout 4 am force-stop --user 0 com.sec.tasmanager >/dev/null 2>&1 || true
timeout 8 pm uninstall -k --user 0 com.samsung.android.easysetup > /data/local/tmp/portkit-easysetup-user-uninstall.txt 2>&1 || true
timeout 4 pm disable-user --user 0 com.samsung.android.easysetup/com.samsung.android.intelligentcontinuity.IntelligentContinuityService >/dev/null 2>&1 || true
if [ "$(timeout 3 settings get global portkit_bluetooth_defaults_version)" != "2" ]; then
 timeout 4 pm enable --user 0 com.sec.android.app.bluetoothagent >/dev/null 2>&1 || true
 timeout 4 pm enable --user 0 com.android.bluetoothmidiservice >/dev/null 2>&1 || true
 timeout 3 settings put system nearby_scanning_enabled 0
 timeout 3 settings put global bluetooth_on 0
 timeout 3 settings put global ble_scan_always_enabled 0
 timeout 3 settings put global portkit_bluetooth_defaults_version 2
fi
log -t PortkitPhonefarm "Unsupported consumers gated; standard framework retained"
