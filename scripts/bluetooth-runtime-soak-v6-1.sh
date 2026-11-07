#!/system/bin/sh
# Disposable, bounded ON collector. Reads state; does not change radio/settings.
set -eu
D=/data/local/tmp/portkit-bt-soak-v6-1
mkdir -p "$D"
[ ! -e "$D/start.txt" ] || exit 1
date +%s > "$D/start.txt"
start=$(cat "$D/start.txt")
echo RUNNING > "$D/status.txt"
cat /proc/sys/kernel/random/boot_id > "$D/boot_id.start"
logcat -b all -d -v epoch -s PortKitBtKeyStore:I '*:S' > "$D/key-store.start.txt"
logcat -b crash -d -v epoch > "$D/crash.start.txt"
logcat -b all -v epoch -T 1 -s PortKitBtKeyStore:I BluetoothManagerService:W bt_btif:W bt_hci:W bt_stack:W '*:S' > "$D/target-window.txt" 2> "$D/target-reader.stderr" &
target_reader=$!
logcat -b crash -v epoch -T 1 > "$D/crash-window.txt" 2> "$D/crash-reader.stderr" &
crash_reader=$!
finished=0
cleanup() {
 kill "$target_reader" "$crash_reader" 2>/dev/null || true
 wait "$target_reader" 2>/dev/null || true
 wait "$crash_reader" 2>/dev/null || true
 [ "$finished" = 1 ] || echo INCOMPLETE > "$D/status.txt"
}
trap cleanup EXIT
while [ "$(( $(date +%s) - start ))" -lt 900 ]; do
 kill -0 "$target_reader" "$crash_reader"
 {
  echo "SAMPLE $(date +%s)"
  cat /proc/uptime
  for name in system_server surfaceflinger keystore2 com.android.bluetooth android.hardware.bluetooth@1.0-service; do
   echo "PID $name $(pidof "$name" || true)"
  done
  timeout 3 settings get global bluetooth_on || true
  getenforce
 } >> "$D/samples.txt"
 sleep 15
done
kill -0 "$target_reader" "$crash_reader"
timeout 8 dumpsys activity exit-info com.android.bluetooth > "$D/exit-info.end.txt" || true
timeout 8 dumpsys bluetooth_manager > "$D/bluetooth-manager.end.txt" || true
cat /proc/sys/kernel/random/boot_id > "$D/boot_id.end"
date +%s > "$D/end.txt"
finished=1
echo COMPLETE > "$D/status.txt"
