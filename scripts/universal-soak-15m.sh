#!/system/bin/sh
# On-device collection survives a transient PC ADB disconnect. No persistent
# configuration changes; only this task's /data/local/tmp output is written.
set -u
umask 077
out="$1"
[ ! -e "$out" ] || exit 1
mkdir -p "$out"
echo "start_epoch=$(date +%s)" >"$out/samples.txt"
echo "start_wall=$(date '+%F %T %z')" >>"$out/samples.txt"
logcat -b all -v threadtime >"$out/logcat.txt" 2>&1 &
logpid=$!
trap 'kill "$logpid" 2>/dev/null; wait "$logpid" 2>/dev/null' EXIT
i=0
while [ "$i" -lt 32 ]; do
    {
        echo "=== sample=$i epoch=$(date +%s) wall=$(date '+%F %T') ==="
        echo "boot_completed=$(getprop sys.boot_completed) selinux=$(getenforce)"
        echo "boot_id=$(cat /proc/sys/kernel/random/boot_id)"
        echo "uptime=$(cut -d' ' -f1 /proc/uptime)"
        for name in system_server surfaceflinger audioserver cameraserver media.codec netd vold keystore2 media.metrics com.android.systemui; do
            echo "$name=$(pidof "$name" 2>/dev/null)"
        done
        for name in surfaceflinger system_server cameraserver; do
            pid="$(pidof "$name" 2>/dev/null)"
            [ -n "$pid" ] && echo "${name}_cgroup=$(tr '\n' ' ' < /proc/$pid/cgroup 2>/dev/null)"
        done
        for group in /dev/cpuset/sf /dev/cpuset/top-app /dev/cpuset/foreground /dev/cpuset/background; do
            [ -d "$group" ] && echo "cpuset:$group cpus=$(cat "$group/cpus" 2>/dev/null) tasks=$(wc -l < "$group/tasks" 2>/dev/null)"
        done
        dumpsys battery 2>/dev/null | grep -E '^  (level:|temperature:|status:)'
        dumpsys -t 5 power 2>/dev/null | grep -E 'Wake Locks:|PARTIAL_WAKE_LOCK|Suspend Blockers:'
    } >>"$out/samples.txt" 2>&1
    pm list packages >/dev/null 2>&1
    cmd activity get-config >/dev/null 2>&1
    if [ $((i % 4)) -eq 0 ]; then
        am start -W -a android.settings.SETTINGS >/dev/null 2>&1
        sleep 2
        input keyevent HOME >/dev/null 2>&1
    fi
    i=$((i + 1))
    sleep 28
done
kill "$logpid" 2>/dev/null
wait "$logpid" 2>/dev/null
trap - EXIT
logcat -d -b crash -v threadtime >"$out/crash.txt" 2>&1
dumpsys batterystats --charged >"$out/batterystats.txt" 2>&1
echo "end_epoch=$(date +%s)" >>"$out/samples.txt"
echo "end_wall=$(date '+%F %T %z')" >>"$out/samples.txt"
echo done >"$out/done"
