#!/usr/bin/env python3
"""Use existing error_code for init's root-disk filesystem status query."""
import hashlib
import json
import struct
import sys
from pathlib import Path

source, target = map(Path, sys.argv[1:])
raw = source.read_bytes()
expected = 'c16260b86d386b2cb7313fb014e575fa96e1c63de7fe7884fdcecaffda6d2b21'
assert hashlib.sha256(raw).hexdigest() == expected
assert raw[:6] == b'\x7fELF\x02\x01'
assert struct.unpack_from('<H', raw, 18)[0] == 183
phoff = struct.unpack_from('<Q', raw, 32)[0]
phsize, phnum = struct.unpack_from('<HH', raw, 54)
def file_offset(va):
    offsets = []
    for i in range(phnum):
        kind, flags, offset, start, _, size, _, _ = struct.unpack_from('<IIQQQQQQ', raw, phoff + i * phsize)
        if kind == 1 and flags & 1 and start <= va < start + size:
            offsets.append(offset + va - start)
    assert len(offsets) == 1
    return offsets[0]
address = 0x9CEBD4
offset = file_offset(address)
old = 0xAA1F03E1  # mov x1, xzr: null error_code pointer (throws on errors)
new = 0x9100E3E1  # add x1, sp, #0x38: existing initialized std::error_code
assert struct.unpack_from('<I', raw, offset)[0] == old
call = file_offset(0x9CEBEC)
assert struct.unpack_from('<I', raw, call)[0] == 0x94000000 | ((0xBCD300 - 0x9CEBEC) // 4)
# The same ec is initialized and passed to the directory iterator constructor.
assert struct.unpack_from('<I', raw, file_offset(0x9CE464))[0] == 0x9100E3E2
patched = bytearray(raw)
struct.pack_into('<I', patched, offset, new)
target.write_bytes(patched)
report = {'source_sha256': expected, 'patched_sha256': hashlib.sha256(patched).hexdigest(),
          'size': len(patched), 'virtual_address': hex(address), 'file_offset': hex(offset),
          'old_instruction': struct.pack('<I', old).hex(), 'new_instruction': struct.pack('<I', new).hex(),
          'effect': 'Use existing std::error_code for GetRootDisk status; failure remains false instead of throwing',
          'policy_or_signature_checks_modified': False}
target.with_suffix('.json').write_text(json.dumps(report, indent=2))
print(json.dumps(report, indent=2))
