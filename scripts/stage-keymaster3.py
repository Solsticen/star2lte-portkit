#!/usr/bin/env python3
"""Stage legacy KM3 in a private library directory, preserving KM4 files."""
from pathlib import Path
import hashlib
import json
import re
import subprocess
import tarfile

kit = Path('/home/mkla1111/s9-port-build/port-kit')
legacy = kit / 'workspace/un1ca/unica/patches/exynos9810_device_stack/embedded/exynos9810_legacy_port'
common = legacy / 'device_port/device/common/vendor'
target = kit / 'inspect/keymaster3-restore'
target.mkdir(exist_ok=True)
records = {}
dependencies = {}
missing = set()
external = set()

def stage(source, rel):
    raw = source.read_bytes()
    assert raw[:6] == b'\x7fELF\x02\x01' and int.from_bytes(raw[18:20], 'little') == 183, rel
    dest = target / rel
    dest.parent.mkdir(parents=True, exist_ok=True)
    dest.write_bytes(raw)
    records[rel] = {'sha256': hashlib.sha256(raw).hexdigest(), 'size': len(raw), 'source': str(source)}
    needed = re.findall(r'\(NEEDED\).*?\[(.*?)\]', subprocess.check_output(['readelf', '-d', str(source)], text=True))
    dependencies[rel] = needed
    for name in needed:
        if 'keymaster' in name or name in {'libcrypto.so', 'libMcClient.so', 'libtlcTeeKeymaster.so'}:
            collect(name)
        else:
            external.add(name)

def collect(name):
    rel = 'lib64/keymaster3/' + name
    if rel in records:
        return
    choices = [common / 'lib64' / name, legacy / 'vendor/lib64' / name]
    path = next((p for p in choices if p.is_file()), None)
    if path is None:
        if name == 'libcrypto.so':
            external.add(name)
        else:
            missing.add(name)
    else:
        stage(path, rel)

stage(common / 'bin/hw/android.hardware.keymaster@3.0-service', 'bin/hw/android.hardware.keymaster@3.0-service')
stage(common / 'lib64/hw/android.hardware.keymaster@3.0-impl.so', 'lib64/hw/android.hardware.keymaster@3.0-impl.so')
stage(legacy / 'device_port/device/star2lte/vendor/lib64/hw/keystore.mdfpp.so', 'lib64/hw/keystore.mdfpp.so')
assert not missing, sorted(missing)
rc = '''service vendor.keymaster-3-0 /vendor/bin/hw/android.hardware.keymaster@3.0-service
    interface android.hardware.keymaster@3.0::IKeymasterDevice default
    class early_hal
    user system
    group system drmrpc
    setenv LD_LIBRARY_PATH /vendor/lib64/keymaster3
    stdio_to_kmsg
'''
rel = 'etc/init/android.hardware.keymaster@3.0-service.rc'
(target / rel).parent.mkdir(parents=True, exist_ok=True)
(target / rel).write_text(rc)
records[rel] = {'sha256': hashlib.sha256(rc.encode()).hexdigest(), 'size': len(rc), 'source': 'diagnostic RC; no EFS actions'}
manifest = {'files': records, 'needed': dependencies, 'external': sorted(external)}
(target / 'manifest.json').write_text(json.dumps(manifest, indent=2))
with tarfile.open(kit / 'inspect/keymaster3-restore.tar', 'w') as archive:
    for name in records:
        archive.add(target / name, arcname=name)
    archive.add(target / 'manifest.json', arcname='manifest.json')
print(json.dumps({'files': list(records), 'external': sorted(external), 'missing': sorted(missing)}, indent=2))
