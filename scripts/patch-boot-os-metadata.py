#!/usr/bin/env python3
"""Correct only the legacy BOOT OS field from the actual installed SYSTEM."""
import argparse
import hashlib
import json
from pathlib import Path
import re
import struct

parser = argparse.ArgumentParser()
parser.add_argument('backup', type=Path)
parser.add_argument('build_prop', type=Path)
parser.add_argument('output', type=Path)
args = parser.parse_args()
before = args.backup.read_bytes()
size = 38973456
sha = lambda raw: hashlib.sha256(raw).hexdigest()
assert len(before) == 57671680
assert sha(before) == '381f3395bff1d74810754d34b5c50b9f35382ee55815f5a435c1cb6e520bced2'
assert sha(before[:size]) == '0d206a2a6492661497e133acbeb38e6df1d68ac9887b8ba3dd937ab7cd6c42c3'
assert before[:8] == b'ANDROID!'
props = dict(line.split('=', 1) for line in args.build_prop.read_text().splitlines() if '=' in line and not line.startswith('#'))
parts = props['ro.build.version.release'].split('.')
assert 1 <= len(parts) <= 3 and all(p.isdigit() for p in parts)
major, minor, micro = (list(map(int, parts)) + [0, 0])[:3]
assert all(0 <= part < 128 for part in (major, minor, micro))
match = re.fullmatch(r'(20\d\d)-(\d\d)-(\d\d)', props['ro.build.version.security_patch'])
assert match
year, month, day = map(int, match.groups())
assert 2000 <= year <= 2127 and 1 <= month <= 12 and 1 <= day <= 31
encoded = (major << 25) | (minor << 18) | (micro << 11) | ((year - 2000) << 4) | month
after = bytearray(before)
struct.pack_into('<I', after, 44, encoded)
assert after[:44] == before[:44] and after[48:] == before[48:]
args.output.write_bytes(after[:size])
report = {'source_build_prop_sha256': sha(args.build_prop.read_bytes()),
          'release': props['ro.build.version.release'], 'security_patch': props['ro.build.version.security_patch'],
          'old_encoded_os_version': hex(struct.unpack_from('<I', before, 44)[0]),
          'new_encoded_os_version': hex(encoded), 'size': size,
          'before_partition_sha256': sha(before), 'after_partition_sha256': sha(after),
          'image_sha256': sha(after[:size]),
          'changed_offsets': [i for i, (a, b) in enumerate(zip(before[:size], after[:size])) if a != b],
          'kernel_ramdisk_dtb_unchanged': True}
args.output.with_suffix('.json').write_text(json.dumps(report, indent=2) + '\n')
print(json.dumps(report, indent=2))
