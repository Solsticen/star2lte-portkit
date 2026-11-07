#!/usr/bin/env python3
"""Propagate the unlocked boot state to a stock Enforcing control image."""
import hashlib
import json
import struct
import sys
from pathlib import Path

source, target = map(Path, sys.argv[1:])
raw = source.read_bytes()
assert hashlib.sha256(raw).hexdigest() == 'eb6acdb9c6e41078365048d22296f1f8cf1ab8f65d34f848ae3ae483e44afc8a'
assert raw[:8] == b'ANDROID!'
fields = struct.unpack_from('<10I', raw, 8)
page = fields[7]
align = lambda n: (n + page - 1) // page * page
sizes = (fields[0], fields[2], fields[4], fields[8])
dtb_offset = page + sum(align(n) for n in sizes[:3])
table = bytearray(raw[dtb_offset:dtb_offset + sizes[3]])
assert struct.unpack_from('<3I', table) == (0x48425444, 2, 6)
addition = b'androidboot.verifiedbootstate=orange'

def properties(blob):
    h = struct.unpack_from('>10I', blob)
    strings = blob[h[3]:h[3] + h[8]]
    pos, stack, result = h[2], [], {}
    while pos < h[2] + h[9]:
        token = struct.unpack_from('>I', blob, pos)[0]
        pos += 4
        if token == 1:
            end = blob.index(0, pos)
            stack.append(blob[pos:end].decode())
            pos = (end + 4) & ~3
        elif token == 2:
            stack.pop()
        elif token == 3:
            length, nameoff = struct.unpack_from('>2I', blob, pos)
            pos += 8
            name = strings[nameoff:strings.index(0, nameoff)].decode()
            result['/'.join(stack) + '/' + name] = (blob[pos:pos + length], pos, length)
            pos = (pos + length + 3) & ~3
        elif token == 4:
            continue
        elif token == 9:
            break
        else:
            raise ValueError(f'Invalid FDT token {token}')
    return result

for index in range(6):
    row = struct.unpack_from('<8I', table, 12 + 32 * index)
    start, slot = row[5:7]
    h = list(struct.unpack_from('>10I', table, start))
    assert h[0] == 0xD00DFEED and h[5] == 17
    blob = bytes(table[start:start + h[1]])
    before = properties(blob)
    value, pos, length = before['/chosen/bootargs']
    assert value.endswith(b'\0') and b'androidboot.verifiedbootstate=' not in value
    value = value[:-1].rstrip() + b' ' + addition + b'\0'
    old_end = pos + ((length + 3) & ~3)
    padded = value + bytes((-len(value)) % 4)
    delta = len(padded) - (old_end - pos)
    updated = bytearray(blob[:pos] + padded + blob[old_end:])
    h[1] += delta
    h[9] += delta
    for field in (2, 3, 4):
        if h[field] >= old_end:
            h[field] += delta
    struct.pack_into('>10I', updated, 0, *h)
    struct.pack_into('>I', updated, pos - 8, len(value))
    after = properties(updated)
    assert before.keys() == after.keys()
    for name in before:
        assert after[name][0] == (value if name == '/chosen/bootargs' else before[name][0])
    assert len(updated) <= slot
    table[start:start + slot] = updated + bytes(slot - len(updated))

patched = bytearray(raw)
cmdline = raw[64:576].split(b'\0')[0].rstrip() + b' ' + addition
assert len(cmdline) < 512
patched[64:576] = cmdline + bytes(512 - len(cmdline))
patched[dtb_offset:dtb_offset + sizes[3]] = table
identity = hashlib.sha1()
offset = page
for size in sizes:
    identity.update(patched[offset:offset + size])
    identity.update(struct.pack('<I', size))
    offset += align(size)
patched[576:608] = identity.digest() + bytes(12)
assert len(patched) == len(raw)
assert patched.count(addition) == 7
assert patched[page:dtb_offset] == raw[page:dtb_offset]
target.write_bytes(patched)
report = {'source_sha256': hashlib.sha256(raw).hexdigest(),
          'sha256': hashlib.sha256(patched).hexdigest(), 'size': len(patched),
          'cmdline': cmdline.decode(), 'dtb_bootargs_updated': 6,
          'other_fdt_properties_unchanged': True,
          'kernel_ramdisk_unchanged': True, 'selinux': 'enforcing'}
target.with_suffix('.json').write_text(json.dumps(report, indent=2))
print(json.dumps(report, indent=2))
