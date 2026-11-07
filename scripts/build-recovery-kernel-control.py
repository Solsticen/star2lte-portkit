#!/usr/bin/env python3
"""Known booting recovery kernel + matching DTB, Android ramdisk retained."""
import hashlib
import json
import struct
import sys
from pathlib import Path

stock_path, recovery_path, output = map(Path, sys.argv[1:])
stock, recovery = stock_path.read_bytes(), recovery_path.read_bytes()
assert hashlib.sha256(stock).hexdigest() == '972e2091663de136858255b571aa73135e4ca054848d226db51df6a281e8b577'
assert stock[:8] == recovery[:8] == b'ANDROID!'
hs, hr = [struct.unpack_from('<10I', data, 8) for data in (stock, recovery)]
assert hs[7] == hr[7] == 2048 and hs[4] == hr[4] == 0
page = hs[7]
align = lambda n: (n + page - 1) // page * page
kernel = recovery[page:page + hr[0]]
assert hashlib.sha256(kernel).hexdigest() == '1228ba84942d1b16f565c42af242eaf1ce084eb373f71cfa40fee74a7e7ef594'
assert kernel[56:60] == b'ARMd'
ramdisk_start = page + align(hs[0])
ramdisk = stock[ramdisk_start:ramdisk_start + hs[2]]
dtb_start = page + align(hr[0]) + align(hr[2])
dtb = recovery[dtb_start:dtb_start + hr[8]]
assert struct.unpack_from('<3I', dtb) == (0x48425444, 2, 1)
row = struct.unpack_from('<8I', dtb, 12)
assert row[3] == 26 and row[4] == 255
old, new = b'androidboot.selinux=permissive', b'androidboot.selinux=enforcing '
assert len(old) == len(new) and dtb.count(old) == 1
dtb = dtb.replace(old, new)
verify_count = dtb.count(b'wait,verify')
dtb = dtb.replace(b'wait,verify', b'wait       ')
header = bytearray(stock[:page])
struct.pack_into('<I', header, 8, len(kernel))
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
output.write_bytes(image)
report = {'size': len(image), 'sha256': hashlib.sha256(image).hexdigest(),
          'kernel_sha256': hashlib.sha256(kernel).hexdigest(),
          'ramdisk_sha256': hashlib.sha256(ramdisk).hexdigest(),
          'dtb_sha256': hashlib.sha256(dtb).hexdigest(),
          'dtb_hardware_revision': [row[3], row[4]],
          'selinux': 'enforcing', 'fstab_verify_flags_removed': verify_count,
          'purpose': 'Diagnostic control only; Android compatibility unproven'}
output.with_suffix('.json').write_text(json.dumps(report, indent=2))
print(json.dumps(report, indent=2))
