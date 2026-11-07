#!/usr/bin/env python3
"""Audit kernel policy format and the serialized permissive domain bitmap."""
import hashlib
import json
import struct
import sys
from pathlib import Path

for filename in sys.argv[1:]:
    data = Path(filename).read_bytes()
    magic, string_size = struct.unpack_from('<II', data)
    assert magic == 0xF97CFF8C
    assert data[8:8 + string_size] == b'SE Linux'
    offset = 8 + string_size
    version, config, symbols, objects = struct.unpack_from('<IIII', data, offset)
    assert 23 <= version <= 33
    offset += 16
    bitmaps = {}
    for name in ('policy_capabilities', 'permissive_domains'):
        map_size, high_bit, node_count = struct.unpack_from('<III', data, offset)
        offset += 12
        assert map_size == 64 and node_count < 100000
        bits = []
        for _ in range(node_count):
            start, bitmap = struct.unpack_from('<IQ', data, offset)
            offset += 12
            bits.extend(start + bit for bit in range(64) if bitmap & (1 << bit))
        bitmaps[name] = bits
    assert not bitmaps['permissive_domains'], 'Policy contains permissive domains'
    print(json.dumps({'file': filename, 'sha256': hashlib.sha256(data).hexdigest(),
                     'format_version': version, 'config': config,
                     'symbol_tables': symbols, 'object_tables': objects, **bitmaps}, indent=2))
