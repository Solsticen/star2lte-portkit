#!/usr/bin/env python3
"""Enforcing stock-kernel control for reading early Android 16 boot failures."""
import hashlib
import json
import struct
import sys
import zipfile
from pathlib import Path

source, output = map(Path, sys.argv[1:])
with zipfile.ZipFile(source) as archive:
    image = bytearray(archive.read('diagnostic/boot.img'))
assert hashlib.sha256(image).hexdigest() == '6c641147a2672e9e5905d3dc91a449a8b1692dc85ed8f1b4683e2a77d87f938a'
old = b'androidboot.selinux=permissive'
new = b'androidboot.selinux=enforcing '
assert len(new) == len(old) and image.count(old) == 7
image = image.replace(old, new)
kernel_size, _, ramdisk_size, _, second_size, _, _, page, dt_size, _ = struct.unpack_from('<10I', image, 8)
align = lambda size: (size + page - 1) // page * page
offset = page
identity = hashlib.sha1()
for size in (kernel_size, ramdisk_size, second_size, dt_size):
    identity.update(image[offset:offset + size])
    identity.update(struct.pack('<I', size))
    offset += align(size)
image[576:608] = identity.digest() + bytes(12)
output.write_bytes(image)
print(json.dumps({'path': str(output), 'size': len(image), 'sha256': hashlib.sha256(image).hexdigest(),
                  'selinux': 'enforcing', 'purpose': 'Stock kernel control with precompiled format30 policy'}, indent=2))
