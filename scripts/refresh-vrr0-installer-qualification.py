
from pathlib import Path as _DeviceMarkerPath
_device_markers = _DeviceMarkerPath(__file__).resolve().parents[1].joinpath('private/device-markers.txt').read_text(encoding='ascii').splitlines()
if len(_device_markers) != 3 or any(len(v.strip()) < 8 for v in _device_markers):
    raise RuntimeError('Restore private/device-markers.txt with the three original device markers')
DEVICE_SERIAL_F, DEVICE_SERIAL_N = (v.strip() for v in _device_markers[:2])
from pathlib import Path
import hashlib
import json
import shutil
import zipfile

root = Path(__file__).resolve().parents[2]
release = root / 'outputs/custom-s947b-u14d-vrr0-20261007'
portable = release / 'installer-ui/PortKit-S947B-U14D-VRR0-Installer'
archive = release / 'PortKit-S947B-U14D-VRR0-Installer-Windows.zip'
receipt = release / 'installer-ui-build.json'
def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()
old = json.loads(receipt.read_text())
assert sha(archive) == old['sha256']
old_lock = json.loads((portable / 'files.sha256.json').read_text())
docs = {'QUALIFICATION.md', 'README-UI.md', 'HUONG-DAN-CAI-ROM-TWRP.md'}
for name, expected in old_lock.items():
    if name not in docs:
        assert sha(portable / name) == expected, 'Unexpected binary/source change: ' + name
backup = release / 'installer-ui-build-before-fresh-20261008.json'
if not backup.exists():
    shutil.copy2(receipt, backup)
else:
    baseline = json.loads(backup.read_text())
    assert baseline['exe_sha256'] == old['exe_sha256']
    assert baseline['engine_sha256'] == old['engine_sha256']
for name in docs:
    text = (release / name).read_text(encoding='utf-8')
    text = text.replace('(fresh-g965f-20261008/REPORT.md)', '(FRESH-G965F-QUALIFICATION.md)')
    (portable / name).write_text(text, encoding='utf-8')
report = (release / 'fresh-g965f-20261008/REPORT.md').read_text()
report = report.replace((', serial `' + DEVICE_SERIAL_F + '`'), '')
report = report.replace('Ordinary app UID 10265', 'Ordinary app')
assert DEVICE_SERIAL_F not in report
(portable / 'FRESH-G965F-QUALIFICATION.md').write_text(report, encoding='utf-8')
names = set(old_lock) | {'FRESH-G965F-QUALIFICATION.md'}
lock = {name: sha(portable / name) for name in sorted(names)}
(portable / 'files.sha256.json').write_text(json.dumps(lock, indent=2))
temp = archive.with_suffix('.qualification.zip')
assert not temp.exists()
with zipfile.ZipFile(temp, 'w', zipfile.ZIP_DEFLATED, compresslevel=6) as z:
    for name in sorted(names | {'files.sha256.json'}):
        z.write(portable / name, portable.name + '/' + name)
with zipfile.ZipFile(temp) as z:
    assert z.testzip() is None
    for name, expected in lock.items():
        assert hashlib.sha256(z.read(portable.name + '/' + name)).hexdigest() == expected
assert lock['PortKit-S947B-U14D-VRR0-Installer.exe'] == old['exe_sha256']
assert lock['source/portkit_deploy.py'] == old['engine_sha256']
temp.replace(archive)
new = old | {
    'size': archive.stat().st_size, 'sha256': sha(archive),
    'qualification_document': json.loads((release / 'release.json').read_text())['qualification'],
    'refresh_scope': 'Documents/qualification receipt only; EXE, engine and ROM pin unchanged; no raw phone logs or device state included'
}
receipt.write_text(json.dumps(new, indent=2))
print(json.dumps(new, indent=2))
