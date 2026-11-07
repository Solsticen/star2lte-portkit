#!/usr/bin/env python3
"""Replace kernel/DTBH; retain ramdisk and derive Android OS metadata from SYSTEM."""
import argparse
import gzip
import hashlib
import json
import lzma
import re
import struct
from pathlib import Path

p = argparse.ArgumentParser()
p.add_argument('mode', choices=['recovery', 'android'])
p.add_argument('template', type=Path)
p.add_argument('kernel', type=Path)
p.add_argument('dtb', type=Path)
p.add_argument('config', type=Path)
p.add_argument('output', type=Path)
p.add_argument('--require-relocatable', action='store_true')
p.add_argument('--system-build-prop', type=Path, help='Required for Android BOOT: actual staged SYSTEM build.prop')
a = p.parse_args()
digest = lambda b: hashlib.sha256(b).hexdigest()
template, kernel, dtb = (x.read_bytes() for x in (a.template, a.kernel, a.dtb))
expected = {'recovery': 'd1ede449555322555ff2fefa78c3cd942116b7bb5bc181783cad7268526f89e3',
            'android': 'adcf0add118b37a4e9068bb5c487817b9b625426c5a0eb1947bcb1d2434236cf'}
assert digest(template) == expected[a.mode]
assert template[:8] == b'ANDROID!' and kernel[56:60] == b'ARMd'
fields = struct.unpack_from('<10I', template, 8)
assert fields[7] == 2048 and fields[4] == 0
assert struct.unpack_from('<3I', dtb) == (0x48425444, 2, 1)
row = struct.unpack_from('<8I', dtb, 12)
assert row[0] == 0x2652 and row[3:5] == (26, 255)
assert b'Samsung Star2 rev26' in dtb
config_bytes = a.config.read_bytes()
start = kernel.index(b'IKCFG_ST') + 8
end = kernel.index(b'IKCFG_ED', start)
assert gzip.decompress(kernel[start:end]) == config_bytes, 'Embedded kernel config mismatch'
config = config_bytes.decode()
for option in ('BPF_SYSCALL', 'BPF_JIT', 'BPF_JIT_ALWAYS_ON', 'CGROUP_BPF',
               'MACH_EXYNOS9810_STAR2LTE_EUR_OPEN', 'SEC_DEBUG_INIT_LOG', 'SEC_DEBUG_LAST_KMSG'):
    assert f'CONFIG_{option}=y\n' in config, option
assert 'CONFIG_KSU=y\n' not in config
assert 'CONFIG_ALWAYS_PERMISSIVE=y\n' not in config
if a.require_relocatable:
    assert 'CONFIG_RELOCATABLE=y\n' in config
page = fields[7]
align = lambda n: (n + page - 1) // page * page
offset = page + align(fields[0])
ramdisk = template[offset:offset + fields[2]]
ramdisk_original_sha256 = digest(ramdisk)
ramdisk_recompressed = False
if ramdisk[:1] == b'\x5d' and 'CONFIG_RD_LZMA=y\n' not in config:
    assert 'CONFIG_RD_GZIP=y\n' in config
    unpacked = lzma.decompress(ramdisk, format=lzma.FORMAT_ALONE)
    assert unpacked[:6] in (b'070701', b'070702')
    ramdisk = gzip.compress(unpacked, compresslevel=9, mtime=0)
    assert gzip.decompress(ramdisk) == unpacked
    ramdisk_recompressed = True
old, new = b'androidboot.selinux=permissive', b'androidboot.selinux=enforcing '
if a.mode == 'android':
    assert dtb.count(old) == 1
    dtb = dtb.replace(old, new)
header = bytearray(template[:page])
os_metadata = None
if a.mode == 'android':
    if a.system_build_prop is None:
        p.error('Android BOOT requires --system-build-prop to avoid stale stock OS metadata')
    props_raw = a.system_build_prop.read_bytes()
    props = dict(line.split('=', 1) for line in props_raw.decode().splitlines() if '=' in line and not line.startswith('#'))
    version_parts = props['ro.build.version.release'].split('.')
    assert 1 <= len(version_parts) <= 3 and all(part.isdigit() for part in version_parts)
    major, minor, micro = (list(map(int, version_parts)) + [0, 0])[:3]
    assert all(0 <= part < 128 for part in (major, minor, micro))
    date = re.fullmatch(r'(20\d\d)-(\d\d)-(\d\d)', props['ro.build.version.security_patch'])
    assert date
    year, month, day = map(int, date.groups())
    assert 2000 <= year <= 2127 and 1 <= month <= 12 and 1 <= day <= 31
    encoded = (major << 25) | (minor << 18) | (micro << 11) | ((year - 2000) << 4) | month
    old_encoded = struct.unpack_from('<I', header, 44)[0]
    struct.pack_into('<I', header, 44, encoded)
    os_metadata = {'release': props['ro.build.version.release'],
                   'security_patch': props['ro.build.version.security_patch'],
                   'before_encoded': hex(old_encoded), 'after_encoded': hex(encoded),
                   'system_build_prop_sha256': digest(props_raw)}
struct.pack_into('<I', header, 8, len(kernel))
struct.pack_into('<I', header, 16, len(ramdisk))
struct.pack_into('<I', header, 40, len(dtb))
identity = hashlib.sha1()
for data in (kernel, ramdisk, b'', dtb):
    identity.update(data)
    identity.update(struct.pack('<I', len(data)))
header[576:608] = identity.digest() + bytes(12)
image = bytes(header)
for data in (kernel, ramdisk, dtb):
    image += data + bytes(align(len(data)) - len(data))
image += b'SEANDROIDENFORCE'
assert len(image) < 57671680
a.output.write_bytes(image)
report = {'mode': a.mode, 'size': len(image), 'sha256': digest(image),
          'template_sha256': digest(template), 'kernel_sha256': digest(kernel),
          'ramdisk_sha256': digest(ramdisk), 'dtb_sha256': digest(dtb),
          'ramdisk_original_sha256': ramdisk_original_sha256,
          'ramdisk_recompressed_to_gzip': ramdisk_recompressed,
          'config_sha256': digest(a.config.read_bytes()),
          'kernel_relocatable': 'CONFIG_RELOCATABLE=y\n' in config,
          'kernel_randomize_base': 'CONFIG_RANDOMIZE_BASE=y\n' in config,
          'source_commit': '914eabe7b6799ab0eb159360a5f9731dd50d0f1d',
          'purpose': 'Compiled kernel diagnostic; not a validated release',
          'os_metadata': os_metadata,
          'recovery_partition_modified': False}
a.output.with_suffix('.json').write_text(json.dumps(report, indent=2))
print(json.dumps(report, indent=2))
