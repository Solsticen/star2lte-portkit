#!/usr/bin/env python3
"""Read-only ELF audit. Missing strong symbols are proof of an incomplete set.

This union audit does not prove linker namespace or symbol version compatibility.
"""
import json
import re
from pathlib import Path
import subprocess
import sys
import tarfile

kit = Path('/home/mkla1111/s9-port-build/port-kit')
label = sys.argv[1] if len(sys.argv) > 1 else 'audioproxy-symbols'
assert re.fullmatch(r'[a-z0-9-]+', label)
root = kit / 'inspect' / label
root.mkdir(exist_ok=True)
with tarfile.open(kit / 'inspect' / (label + '.tar')) as archive:
    archive.extractall(root, filter='data')
exports = set()
imports = {}
paths = [root / name.replace('/', '_') for name in (root / 'paths.txt').read_text().splitlines()]
for path in sorted(set(paths)):
    if not path.is_file() or path.read_bytes()[:4] != b'\x7fELF':
        continue
    needed = set()
    listing = subprocess.check_output(['readelf', '--dyn-syms', '--wide', str(path)], text=True)
    for line in listing.splitlines():
        match = re.match(r'^\s*\d+:\s+\S+\s+\S+\s+.+?\s+(GLOBAL|WEAK|UNIQUE|LOCAL)\s+\S+\s+(\S+)\s+(\S+)', line)
        if not match:
            continue
        binding, index, name = match.groups()
        name = name.split('@')[0]
        if index == 'UND' and binding == 'GLOBAL':
            needed.add(name)
        elif index != 'UND' and binding in ('GLOBAL', 'WEAK', 'UNIQUE'):
            exports.add(name)
    imports[path.name] = needed
missing = {name: sorted(symbols - exports) for name, symbols in imports.items() if symbols - exports}
(root / 'missing-symbols.json').write_text(json.dumps(missing, indent=2))
print(json.dumps(missing, indent=2))
