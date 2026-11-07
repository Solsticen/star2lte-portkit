#!/system/bin/sh
# Attach logging to an already running older collector, stopping only our child.
set -u
out="$1"
[ -f "$out/samples.txt" ] && [ ! -e "$out/live-logcat.txt" ] || exit 1
umask 077
logcat -b all -v threadtime >"$out/live-logcat.txt" 2>&1 &
logpid=$!
trap 'kill "$logpid" 2>/dev/null; wait "$logpid" 2>/dev/null' EXIT
while [ ! -f "$out/done" ]; do sleep 5; done
kill "$logpid" 2>/dev/null
wait "$logpid" 2>/dev/null
trap - EXIT
echo done >"$out/stream-done"
