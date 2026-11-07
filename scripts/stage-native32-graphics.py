#!/usr/bin/env python3
"""Stage graphics dependency closure for review; does not modify a ROM."""
from pathlib import Path
import hashlib
import json
import re
import subprocess
import tarfile

kit = Path('/home/mkla1111/s9-port-build/port-kit')
source = kit / 'workspace/un1ca/unica/patches/exynos9810_device_stack/embedded/exynos9810_legacy_port/device_port/patches/general_fixes/system/lib'
target = kit / 'inspect/native32-graphics'
target.mkdir(exist_ok=True)
vndk = set((kit / 'inspect/vndk33-lib-inventory.txt').read_text().split())
existing = set('libc.so libm.so libdl.so libdl_android.so libc++.so libbinder.so libutils.so libcutils.so libbase.so libprocessgroup.so libapexsupport.so libbinder_ndk.so liblog.so libsync.so libz.so libvndksupport.so libcgrouprc.so'.split())
roots = ['libEGL.so', 'libGLESv1_CM.so', 'libGLESv2.so', 'libGLESv3.so', 'libnativewindow.so', 'libui.so']
vndk_links = set()
staged = {}
missing = set()

def collect(name):
    if name in staged or name in existing:
        return
    path = source / name
    if not path.is_file():
        missing.add(name)
        return
    raw = path.read_bytes()
    assert raw[:6] == b'\x7fELF\x01\x01' and int.from_bytes(raw[18:20], 'little') == 40, name
    listing = subprocess.check_output(['readelf', '-d', str(path)], text=True)
    needed = re.findall(r'\(NEEDED\).*?\[(.*?)\]', listing)
    staged[name] = {'sha256': hashlib.sha256(raw).hexdigest(), 'size': len(raw), 'needed': needed}
    (target / name).write_bytes(raw)
    for dep in needed:
        if dep in existing:
            continue
        if dep in vndk and dep not in roots:
            vndk_links.add(dep)
        else:
            collect(dep)

for name in roots:
    collect(name)
manifest = {'files': staged, 'vndk_links': sorted(vndk_links), 'missing': sorted(missing)}
(target / 'manifest.json').write_text(json.dumps(manifest, indent=2))
with tarfile.open(kit / 'inspect/native32-graphics.tar', 'w') as archive:
    for name in sorted(staged):
        archive.add(target / name, arcname=name)
    archive.add(target / 'manifest.json', arcname='manifest.json')
print(json.dumps(manifest, indent=2))
