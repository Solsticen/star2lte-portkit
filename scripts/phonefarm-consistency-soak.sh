#!/system/bin/sh
# Temporary read-only acceptance run, started once after boot.
umask 077
D=/data/local/tmp/portkit-phonefarm-soak
mkdir -p "$D"
sleep 45
for trial in $(seq 1 90); do
 [ "$(getprop init.svc.portkit_pf_consumers)" = stopped ] && break
 sleep 1
done
while [ "$(getprop init.svc.portkit_pf_appcheck)" = running ]; do sleep 1; done
echo RUNNING > "$D/status.txt"
start=$(cut -d . -f 1 /proc/uptime)
boot=$(cat /proc/sys/kernel/random/boot_id)
critical() {
 for name in system_server com.android.systemui keystore2 surfaceflinger; do
  printf '%s=' "$name"; pidof "$name"
 done
}
critical > "$D/critical-before.txt"
logcat -b main -b system -b events -b crash -v threadtime -T 1 > "$D/runtime.log" 2> "$D/logcat-stderr.txt" &
logger=$!
trap 'kill "$logger" 2>/dev/null; wait "$logger" 2>/dev/null' EXIT
CLASSPATH=/data/local/tmp/portkit-keystore-probe.jar timeout 20 app_process /system/bin PortkitKeystoreProbe > "$D/tee-aes.log" 2>&1
CLASSPATH=/data/local/tmp/PortkitAttestationProbe.jar timeout 20 app_process /system/bin PortkitAttestationProbe attest > "$D/tee-ec.log" 2>&1
index=0
while :; do
 now=$(cut -d . -f 1 /proc/uptime)
 elapsed=$((now-start))
 S="$D/state-$index.txt"
 {
  echo ELAPSED_SECONDS=$elapsed
  date
  cat /proc/sys/kernel/random/boot_id
  cat /proc/uptime
  getprop sys.boot_completed
  getenforce
  critical
  ps -A | grep -E 'keymaster|gatekeeper|security.sem|mobicore|mcDriver|VaultKeeper|imsservice|tasmanager|emservice|at_distributor|face.*service|bluetooth.*service'
  timeout 4 dumpsys battery | grep '^  temperature:'
  timeout 4 dumpsys power | grep -E 'mWakefulness=|mHoldingWakeLock|Wake Locks:|PARTIAL_WAKE_LOCK|Suspend Blockers:'
  timeout 4 top -b -n 1 -m 12
 } > "$S" 2>&1
 critical > "$D/critical-now.txt"
 echo "$elapsed $index" > "$D/progress.txt"
 if [ "$(cat /proc/sys/kernel/random/boot_id)" != "$boot" ]; then
  echo FAILED_BOOT_CHANGED > "$D/status.txt"; break
 fi
 if ! cmp -s "$D/critical-before.txt" "$D/critical-now.txt"; then
  echo FAILED_CRITICAL_PROCESS_CHANGED > "$D/status.txt"; break
 fi
 if [ "$(wc -c < "$D/runtime.log")" -gt 200000000 ]; then
  echo FAILED_LOG_SIZE_LIMIT > "$D/status.txt"; break
 fi
 temperature=$(grep '^  temperature:' "$S" | head -1 | awk '{print $2}')
 if [ "${temperature:-0}" -ge 450 ]; then
  echo FAILED_HIGH_TEMPERATURE > "$D/status.txt"; break
 fi
 if [ "$elapsed" -ge 1200 ]; then
  echo CAPTURE_COMPLETE_REVIEW_REQUIRED > "$D/status.txt"; break
 fi
 index=$((index+1))
 sleep 60
done
echo "$elapsed $index" > "$D/progress.txt"
timeout 4 logcat -b crash -d > "$D/crash-final.log" 2>&1
log -t PortkitPhonefarm "Consistency soak finished: $(cat "$D/status.txt")"
