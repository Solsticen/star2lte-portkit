#!/usr/bin/env python3
"""Boot DS-ACK with TWRP userspace through BOOT; do not change RECOVERY."""
import hashlib
import json
import struct
import sys
from pathlib import Path

dsack_file, recovery_file, output = map(Path, sys.argv[1:])
dsack, recovery = dsack_file.read_bytes(), recovery_file.read_bytes()
assert hashlib.sha256(dsack).hexdigest() == 'fa76fdecebc547ae3bc6c9713fd8220114cca10f4ec6c3a98aa10741fae4e72b'
assert hashlib.sha256(recovery).hexdigest() == 'd1ede449555322555ff2fefa78c3cd942116b7bb5bc181783cad7268526f89e3'
hd, hr = [struct.unpack_from('<10I', r, 8) for r in (dsack, recovery)]
page = hd[7]
assert page == hr[7] == 2048 and hd[4] == hr[4] == 0
align = lambda n: (n + page - 1) // page * page
kernel = dsack[page:page + hd[0]]
ramdisk_start = page + align(hr[0])
ramdisk = recovery[ramdisk_start:ramdisk_start + hr[2]]
dtb_start = page + align(hd[0]) + align(hd[2])
dtb = dsack[dtb_start:dtb_start + hd[8]]
old, new = b'androidboot.selinux=enforcing ', b'androidboot.selinux=permissive'
assert dtb.count(old) == 1
dtb = dtb.replace(old, new)
header = bytearray(dsack[:page])
assert header.count(old) == 1
header = header.replace(old, new)
struct.pack_into('<I', header, 16, len(ramdisk))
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
          'purpose': 'Kernel-only compatibility test with TWRP userspace in BOOT',
          'recovery_partition_modified': False, 'android_normal_boot': False}
output.with_suffix('.json').write_text(json.dumps(report, indent=2))
print(json.dumps(report, indent=2))
