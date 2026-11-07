
from pathlib import Path as _DeviceMarkerPath
_device_markers = _DeviceMarkerPath(__file__).resolve().parents[1].joinpath('private/device-markers.txt').read_text(encoding='ascii').splitlines()
if len(_device_markers) != 3 or any(len(v.strip()) < 8 for v in _device_markers):
    raise RuntimeError('Restore private/device-markers.txt with the three original device markers')
DEVICE_SERIAL_F, DEVICE_SERIAL_N = (v.strip() for v in _device_markers[:2])
from pathlib import Path
import hashlib
import json
import shutil

K = Path('/home/mkla1111/s9-port-build/port-kit')
source = K / 'scripts'
destination = K / 'workspace/custom-s947b-u14d-vrr0-20261007/out'
receipt = json.loads((source / 'installer-ui-build.json').read_text())
tool = source / receipt['file']
assert hashlib.sha256(tool.read_bytes()).hexdigest() == receipt['sha256']
assert receipt['rom_sha256'] == 'b229ea6a5f2d83836697b7e40a2bfebbeaf868532235da1084873188b1424851'
files = [receipt['file'], 'installer-ui-build.json', 'QUALIFICATION.md', 'README-UI.md',
         'HUONG-DAN-CAI-ROM-TWRP.md', 'release.json', 'Deploy-Universal.py']
for name in files:
    shutil.copyfile(source / name, destination / name)
report = (source / 'FRESH-G965F-QUALIFICATION.md').read_text()
assert DEVICE_SERIAL_F not in report
public = destination / 'fresh-g965f-20261008'
public.mkdir(exist_ok=True)
(public / 'REPORT.md').write_text(report)
assert hashlib.sha256((destination / receipt['file']).read_bytes()).hexdigest() == receipt['sha256']
print(json.dumps({'published_tool_sha256': receipt['sha256'],
                  'scope': 'Installer and sanitized qualification documents only; no raw phone logs or device state'}, indent=2))
