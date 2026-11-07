#!/usr/bin/env python3
"""Read relevant properties from the FDT entries of a Samsung DTBH image."""
import json
import struct
import sys
from pathlib import Path

raw = Path(sys.argv[1]).read_bytes()
magic = b"\xd0\x0d\xfe\xed"
start = 0
while True:
    offset = raw.find(magic, start)
    if offset < 0:
        break
    header = struct.unpack_from(">10I", raw, offset)
    _, size, struct_offset, strings_offset, _, _, _, _, strings_size, struct_size = header
    blob = raw[offset:offset + size]
    strings = blob[strings_offset:strings_offset + strings_size]
    pos = struct_offset
    stack = []
    result = {}
    while pos < struct_offset + struct_size:
        token = struct.unpack_from(">I", blob, pos)[0]
        pos += 4
        if token == 1:
            end = blob.index(0, pos)
            stack.append(blob[pos:end].decode("utf-8", "replace"))
            pos = (end + 4) & ~3
        elif token == 2:
            stack.pop()
        elif token == 3:
            length, name_offset = struct.unpack_from(">2I", blob, pos)
            pos += 8
            name_end = strings.index(0, name_offset)
            name = strings[name_offset:name_end].decode()
            value = blob[pos:pos + length]
            pos = (pos + length + 3) & ~3
            path = "/".join(stack) + "/" + name
            if "--all" in sys.argv or any(x in path for x in ("chosen/", "ramoops", "sec-debug", "sec_debug", "sec-log", "sec_log", "firmware/android/fstab", "exynos-snapshot", "reserved-memory/")):
                if value and all(x == 0 or 32 <= x < 127 for x in value):
                    rendered = value.rstrip(b"\0").decode().replace("\0", " | ")
                else:
                    rendered = value.hex()
                result[path] = rendered
        elif token == 4:
            continue
        elif token == 9:
            break
        else:
            raise SystemExit(f"Unexpected FDT token {token}")
    print(json.dumps({"offset": offset, "size": size, "properties": result}, indent=2))
    start = offset + size
