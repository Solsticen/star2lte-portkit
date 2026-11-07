#!/usr/bin/env python3
"""Scope legacy KM3 ELF dependencies without changing shared KM4 files."""
from pathlib import Path
import hashlib
import json
import shutil
import subprocess
import tarfile

kit = Path('/home/mkla1111/s9-port-build/port-kit')
source = kit / 'inspect/keymaster3-restore'
target = kit / 'inspect/keymaster3-runpath'
records = {}
runpath = '/vendor/lib64/keymaster3'
for original in sorted(source.rglob('*')):
    if not original.is_file() or original.read_bytes()[:4] != b'\x7fELF':
        continue
    rel = original.relative_to(source)
    dest = target / rel
    dest.parent.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(original, dest)
    def needed(path):
        return sorted(subprocess.check_output(['patchelf', '--print-needed', str(path)], text=True).splitlines())
    before = needed(original)
    subprocess.run(['patchelf', '--set-rpath', runpath, str(dest)], check=True)
    assert needed(dest) == before
    assert subprocess.check_output(['patchelf', '--print-rpath', str(dest)], text=True).strip() == runpath
    dynamic = subprocess.check_output(['readelf', '-d', str(dest)], text=True)
    assert '(RUNPATH)' in dynamic and '(RPATH)' not in dynamic
    records[str(rel)] = {'before_sha256': hashlib.sha256(original.read_bytes()).hexdigest(),
                         'sha256': hashlib.sha256(dest.read_bytes()).hexdigest(),
                         'size': dest.stat().st_size, 'needed': before, 'runpath': runpath}
assert len(records) == 13, len(records)
(kit / 'inspect/keymaster3-runpath-manifest.json').write_text(json.dumps(records, indent=2) + '\n')
with tarfile.open(kit / 'inspect/keymaster3-runpath.tar', 'w') as archive:
    for rel in records:
        archive.add(target / rel, arcname=rel)
print('KM3 RUNPATH patch verified for', len(records), 'ELFs; DT_NEEDED preserved')
