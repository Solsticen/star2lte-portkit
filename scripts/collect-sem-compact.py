"""Capture on device, return compact SEM results to avoid large USB streams."""

from pathlib import Path as _DeviceMarkerPath
_device_markers = _DeviceMarkerPath(__file__).resolve().parents[1].joinpath('private/device-markers.txt').read_text(encoding='ascii').splitlines()
if len(_device_markers) != 3 or any(len(v.strip()) < 8 for v in _device_markers):
    raise RuntimeError('Restore private/device-markers.txt with the three original device markers')
DEVICE_SERIAL_F, DEVICE_SERIAL_N = (v.strip() for v in _device_markers[:2])
import subprocess
from pathlib import Path
root = Path('outputs/debug-20261006/metadata-sem')
cmd = r'''umask 077
D=/data/local/tmp/portkit-sem-hidl
echo PORTKIT_COMPACT_CAPTURE_START
timeout 4 logcat -b main -b system -d -v threadtime > "$D/boot-main-system.log"
echo PORTKIT_LOGCAT_EXIT=$?
grep -iv ' I adbd ' "$D/boot-main-system.log" > "$D/boot-main-system-no-adbd.log"
echo PORTKIT_LOG_LINES
wc -l "$D/boot-main-system.log"
echo PORTKIT_AIDL_SEM_WAIT_LINES
grep -c 'vendor.samsung.hardware.security.sem.ISehSem/default' "$D/boot-main-system-no-adbd.log" || true
echo PORTKIT_SEM_RECORDS
grep -i -E 'SEC_ESE|security\.sem|SEM_HAL|SEM_TLC|SemService' "$D/boot-main-system-no-adbd.log" | tail -n 70 | tail -c 14000
echo PORTKIT_HIDL_REGISTRY
timeout 4 lshal --neat 2>"$D/lshal-warnings.txt" | grep 'security.sem' || true
echo PORTKIT_COMPACT_CAPTURE_END
'''
try:
    p = subprocess.run([r'C:\adb\adb.exe', '-s', DEVICE_SERIAL_F, 'shell', cmd], capture_output=True, timeout=20)
    data = p.stdout + p.stderr
    status = p.returncode
except subprocess.TimeoutExpired as exc:
    data = (exc.stdout or b'') + (exc.stderr or b'')
    status = 124
(root / 'sem-postboot-compact.txt').write_bytes(data)
print(data.decode(errors='replace'))
raise SystemExit(status)
