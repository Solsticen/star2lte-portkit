#!/usr/bin/env python3
"""Assemble a complete boot image from the intended ROM template and kernel."""
import hashlib
import json
import struct
import zipfile
from pathlib import Path

kit = Path('/home/mkla1111/s9-port-build/port-kit')
with zipfile.ZipFile(kit / 'workspace/un1ca/out/UN1CA_3.2.0-null_25691001_star2lte-sign.zip') as archive:
    template = archive.read('exynos9810/ramdisk.img')
assert hashlib.sha256(template).hexdigest() == '1b059d65c342ceb41fcd32bb06545bd75265ff674337d3a0d00efcf2a2932b4d'
assert template[:8] == b'ANDROID!', 'Template is not an Android boot image'
fields = struct.unpack_from('<10I', template, 8)
assert fields[0] == 0 and fields[4] == 0 and fields[7] == 2048
page = fields[7]
align = lambda n: (n + page - 1) // page * page
ramdisk = template[page:page + fields[2]]
assert ramdisk[:2] == b'\x1f\x8b'
kernel = (kit / 'inspect/dsack-native/kernel').read_bytes()
dtb = (kit / 'inspect/dsack-native/dtb').read_bytes()
assert hashlib.sha256(kernel).hexdigest() == 'cdaa4b6d42f9a5cfdfba0e7cee5327e55b50a396e595ecd4c82ae0cc477102a6'
assert hashlib.sha256(dtb).hexdigest() == '20917e427ea02fd219bff84afa119593b5225dec1b7b0347481f9e2596b7cc9b'
assert kernel[56:60] == b'ARMd', 'Unexpected arm64 Image header'
assert dtb[:4] == b'DTBH'
old = b'androidboot.selinux=permissive'
new = b'androidboot.selinux=enforcing '
assert len(old) == len(new)
assert dtb.count(old) == 1
dtb = dtb.replace(old, new)
header = bytearray(template[:page])
struct.pack_into('<I', header, 8, len(kernel))
struct.pack_into('<I', header, 16, len(ramdisk))
struct.pack_into('<I', header, 40, len(dtb))
assert header.count(old) == 1
header = header.replace(old, new)
identity = hashlib.sha1()
for data in (kernel, ramdisk, b'', dtb):
    identity.update(data)
    identity.update(struct.pack('<I', len(data)))
header[576:608] = identity.digest() + bytes(12)
image = bytes(header)
for data in (kernel, ramdisk, dtb):
    image += data + bytes(align(len(data)) - len(data))
image += b'SEANDROIDENFORCE'
assert len(image) <= 57671680
path = kit / 'inspect/UN1CA-complete-dsack-enforcing-boot.img'
path.write_bytes(image)
report = {
    'path': str(path), 'size': len(image), 'sha256': hashlib.sha256(image).hexdigest(),
    'template_sha256': hashlib.sha256(template).hexdigest(),
    'kernel_sha256': hashlib.sha256(kernel).hexdigest(),
    'ramdisk_sha256': hashlib.sha256(ramdisk).hexdigest(),
    'dtb_enforcing_sha256': hashlib.sha256(dtb).hexdigest(),
    'cmdline': bytes(header[64:576]).split(b'\0')[0].decode(),
}
(kit / 'inspect/UN1CA-complete-dsack-enforcing-boot.json').write_text(json.dumps(report, indent=2))
print(json.dumps(report, indent=2))
