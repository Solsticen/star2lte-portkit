"""Read code-file identity and existing daemon logs; no TA/control operations."""

from pathlib import Path as _DeviceMarkerPath
_device_markers = _DeviceMarkerPath(__file__).resolve().parents[1].joinpath('private/device-markers.txt').read_text(encoding='ascii').splitlines()
if len(_device_markers) != 3 or any(len(v.strip()) < 8 for v in _device_markers):
    raise RuntimeError('Restore private/device-markers.txt with the three original device markers')
DEVICE_SERIAL_F, DEVICE_SERIAL_N = (v.strip() for v in _device_markers[:2])
import subprocess
from pathlib import Path
cmd = r'''sha256sum /vendor/app/mcRegistry/fffffffff0000000000000000000001b.tlbin
D=/data/local/tmp/portkit-sem-hidl
echo PORTKIT_SEM_LOAD_DAEMON_LOG
grep -i -E 'fffffffff0000000000000000000001b|McDaemon|MobiCore|open.session.*(fail|error)|trustlet.*(fail|error)' "$D/boot-main-system.log" | tail -n 55 | tail -c 9000
'''
p = subprocess.run([r'C:\adb\adb.exe', '-s', DEVICE_SERIAL_F, 'shell', cmd], capture_output=True, timeout=10)
Path('outputs/debug-20261006/metadata-sem/sem-ta-device-evidence.txt').write_bytes(p.stdout+p.stderr)
print(p.stdout.decode(errors='replace'))
print(p.stderr.decode(errors='replace'))
