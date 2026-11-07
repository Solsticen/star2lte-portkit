import gzip
import hashlib
import json
import shutil
import sys
from pathlib import Path

root = Path('/home/mkla1111/s9-port-build/port-kit/workspace/fresh-g965n')
name = sys.argv[1]
record = json.loads((root / 'input' / (name + '.delta.json')).read_text())
base = root / 'delta-base' / (name + '.img')
target = root / 'input' / (name + '.img')
def sha(path):
    h = hashlib.sha256()
    with path.open('rb') as stream:
        while block := stream.read(8 * 1024 * 1024): h.update(block)
    return h.hexdigest()
if sha(base) != record['base_sha256']:
    raise RuntimeError('Delta reference hash mismatch')
delta = root / 'input' / (name + '.delta.gz')
if sha(delta) != record['delta_sha256']:
    raise RuntimeError('Delta transfer hash mismatch')
if target.exists(): raise RuntimeError('Target exists; preserve for inspection')
shutil.copyfile(base, target)
with gzip.open(delta, 'rb') as reader, target.open('r+b') as writer:
    previous_end = 0
    for entry in record['records']:
        offset, size = entry['offset'], entry['size']
        if offset < previous_end or offset + size > record['size']:
            raise RuntimeError('Invalid/overlapping delta ranges')
        block = reader.read(size)
        if len(block) != size: raise RuntimeError('Truncated delta')
        writer.seek(offset); writer.write(block)
        previous_end = offset + size
    if reader.read(1): raise RuntimeError('Trailing delta bytes')
if target.stat().st_size != record['size'] or sha(target) != record['target_sha256']:
    raise RuntimeError('Reconstructed snapshot hash mismatch')
print('RECONSTRUCTED_SNAPSHOT_PASS', name, record['target_sha256'], flush=True)
