#!/usr/bin/env python3
"""Stage pinned legacy ARM32 native libraries for dependency diagnostics."""
from pathlib import Path
import hashlib
import json
import tarfile

kit = Path('/home/mkla1111/s9-port-build/port-kit')
source = kit / 'workspace/un1ca/unica/patches/exynos9810_device_stack/embedded/exynos9810_legacy_port/device_port/patches/general_fixes/system/lib'
target = kit / 'inspect/arm32-platform-bridge'
target.mkdir(exist_ok=True)
names = ['libbinder_ndk.so', 'liblog.so', 'libsync.so', 'libz.so', 'libcgrouprc.so',
         'libvndksupport.so', 'libbinder.so', 'libutils.so', 'libcutils.so',
         'libbase.so', 'libc++.so', 'libnativewindow.so', 'libhardware.so',
         'libprocessgroup.so', 'libapexsupport.so']
manifest = {}
for name in names:
    raw = (source / name).read_bytes()
    assert raw[:6] == b'\x7fELF\x01\x01' and int.from_bytes(raw[18:20], 'little') == 40, name
    (target / name).write_bytes(raw)
    manifest[name] = {'sha256': hashlib.sha256(raw).hexdigest(), 'size': len(raw)}
(target / 'manifest.json').write_text(json.dumps(manifest, indent=2))
(target / 'SHA256SUMS').write_text(''.join(f'{v["sha256"]}  {k}\n' for k, v in manifest.items()))
with tarfile.open(kit / 'inspect/arm32-platform-bridge.tar', 'w') as tar:
    for path in sorted(target.iterdir()):
        tar.add(path, arcname=path.name)
print(json.dumps(manifest, indent=2))
