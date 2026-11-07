"""Read exact ROM code for F06/F07 in an isolated directory; no device access."""
from pathlib import Path
import hashlib
import json
import shutil
import subprocess
import zipfile

K = Path('/home/mkla1111/s9-port-build/port-kit')
R = K / 'workspace/custom-s947b-u14d-vrr0-20261007/tree'
A = K / 'inspect/rom-fix-20261010/telemetry-usb'
J = K / 'workspace/un1ca/out/tools/bin/apktool.jar'
F = R / 'system/system/framework/framework.jar'
S = R / 'system/system/framework/services.jar'
sha = lambda p: hashlib.sha256(p.read_bytes()).hexdigest()
assert sha(F) == '203c7fb4f0570d28fec6071a92f518e80a70f5f364737ce2db783f6a85fb4c36'
assert sha(S) == '3fbc61950b2478e61b00bfba73f21501e0a080bf8e2dcd5ae0b3e14d601daae8'
assert not A.exists()
A.mkdir()
jobs = [
    (F, 'classes5.dex', [
        'Lcom/android/internal/os/KernelCpuUidTimeReader$KernelCpuUidUserSysTimeReader;',
        'Lcom/android/internal/os/KernelCpuUidTimeReader;',
        'Lcom/android/internal/os/KernelCpuUidBpfMapReader;',
        'Lcom/android/internal/os/KernelCpuProcStringReader;']),
    (S, 'classes2.dex', [
        'Lcom/android/server/power/stats/BluetoothPowerStatsCollector;',
        'Lcom/android/server/power/stats/BluetoothPowerStatsCollector$1;',
        'Lcom/android/server/power/stats/BatteryStatsImpl;'])
]
for jar, entry, classes in jobs:
    target = A / (jar.stem + '-' + entry)
    with zipfile.ZipFile(jar) as z:
        target.write_bytes(z.read(entry))
    p = subprocess.run(['java', '-cp', str(J), 'com.android.tools.smali.baksmali.Main',
                        'disassemble', str(target), '-o', str(A / jar.stem),
                        '-c', ','.join(classes)], capture_output=True, text=True, timeout=180)
    (A / (jar.stem + '.log')).write_text(p.stdout + p.stderr)
    assert p.returncode == 0, p.stderr
for path in ['vendor/etc/init/init.samsungexynos9810.usb.rc',
             'system/system/etc/init/hw/init.usb.rc',
             'system/system/etc/init/hw/init.usb.configfs.rc']:
    target = A / 'usb-reference' / path
    target.parent.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(R / path, target)
record = dict(framework_sha256=sha(F), services_sha256=sha(S),
    files={str(p.relative_to(A)): sha(p) for p in A.rglob('*') if p.is_file()},
    scope='Read-only code extraction; original build inputs unchanged; no phone or lock data access')
(A / 'input-lock.json').write_text(json.dumps(record, indent=2) + '\n')
print(json.dumps(record, indent=2))
