#!/system/bin/sh
# Bounded, disposable collector, normal shell UID. No system configuration writes.
set -eu
D=/data/local/tmp/portkit-bt-soak-v5
mkdir -p "$D"
[ ! -e "$D/start.txt" ] || exit 1
date +%s > "$D/start.txt"
start=$(cat "$D/start.txt")
cat /proc/sys/kernel/random/boot_id > "$D/boot_id.start"
logcat -b crash -d -t 100 > "$D/crash.start.txt"
while [ "$(( $(date +%s) - start ))" -lt 600 ]; do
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
logcat -b crash -d -t 100 > "$D/crash.end.txt"
timeout 8 dumpsys activity exit-info com.android.bluetooth > "$D/exit-info.end.txt" || true
logcat -d -t 5000 | grep -Ei 'hci_timeout|abort_after_time_out|Unknown OpCode|DBFW|Failed to get getKeyIV|avc:.*vaultkeeper|Bluetooth.*(CRASH|RESTARTED)' > "$D/target-errors.end.txt" || true
cat /proc/sys/kernel/random/boot_id > "$D/boot_id.end"
date +%s > "$D/end.txt"
echo COMPLETE > "$D/status.txt"
