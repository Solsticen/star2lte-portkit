#!/usr/bin/env python3
"""Pinned ARM64 apexd compatibility patch: buffered backing-file reads."""
import hashlib
import json
import struct
import sys
from pathlib import Path

source, target = map(Path, sys.argv[1:])
original = source.read_bytes()
expected = 'd8aa88aae4ed0cba00394d2af877c42b2094299d77248b0af89c1f42f5b1e970'
assert hashlib.sha256(original).hexdigest() == expected
assert original[:6] == b'\x7fELF\x02\x01'
assert struct.unpack_from('<H', original, 18)[0] == 183
address = 0x9D9D8
phoff = struct.unpack_from('<Q', original, 32)[0]
phsize, phnum = struct.unpack_from('<HH', original, 54)
matches = []
for i in range(phnum):
    kind, flags, offset, va, _, size, _, _ = struct.unpack_from('<IIQQQQQQ', original, phoff + i * phsize)
    if kind == 1 and flags & 1 and va <= address < va + size:
        matches.append(offset + address - va)
assert len(matches) == 1
offset = matches[0]
# llvm-objdump establishes this is the ConfigureLoopDevice backing-file open,
# followed by __open_2@plt at 0x9D9E8. No signature/verity check is changed.
old = struct.pack('<I', 0x52A00121)  # mov w1, #0x90000: O_CLOEXEC | O_DIRECT
new = struct.pack('<I', 0x52A00101)  # mov w1, #0x80000: O_CLOEXEC
assert original[offset:offset + 4] == old
assert struct.unpack_from('<I', original, offset + 16)[0] == 0x94000000 | ((0xE7660 - (address + 16)) // 4)  # bl __open_2
patched = bytearray(original)
patched[offset:offset + 4] = new
assert len(patched) == len(original)
assert [i for i, (a, b) in enumerate(zip(original, patched)) if a != b] == [offset]
target.write_bytes(patched)
report = {'source_sha256': expected, 'patched_sha256': hashlib.sha256(patched).hexdigest(),
          'size': len(patched), 'instruction_virtual_address': hex(address),
          'file_offset': hex(offset), 'old_instruction': old.hex(), 'new_instruction': new.hex(),
          'changed_bytes': 1, 'effect': 'Remove O_DIRECT only from loop backing-file open',
          'apex_packages_modified': False, 'signature_and_verity_checks_modified': False}
target.with_suffix('.json').write_text(json.dumps(report, indent=2))
print(json.dumps(report, indent=2))
