"""Bounded read-only kernel trace for the installed SEM trial."""

from pathlib import Path as _DeviceMarkerPath
_device_markers = _DeviceMarkerPath(__file__).resolve().parents[1].joinpath('private/device-markers.txt').read_text(encoding='ascii').splitlines()
if len(_device_markers) != 3 or any(len(v.strip()) < 8 for v in _device_markers):
    raise RuntimeError('Restore private/device-markers.txt with the three original device markers')
DEVICE_SERIAL_F, DEVICE_SERIAL_N = (v.strip() for v in _device_markers[:2])
from pathlib import Path
import subprocess
cmd = r'''umask 077
D=/data/local/tmp/portkit-sem-hidl
timeout 3 logcat -b kernel -d -v threadtime > "$D/kernel-log.txt"
grep -i -E 'mobicore|trustlet|mcDaemon|security.sem|sem_hal|gud|mcd:|tee.*error' "$D/kernel-log.txt" | tail -n 35 | tail -c 6500
'''
p = subprocess.run([r'C:\adb\adb.exe', '-s', DEVICE_SERIAL_F, 'shell', cmd],
                   timeout=8, capture_output=True)
Path('outputs/debug-20261006/metadata-sem/sem-kernel-trace.txt').write_bytes(p.stdout+p.stderr)
print(p.stdout.decode(errors='replace'))
print(p.stderr.decode(errors='replace'))
