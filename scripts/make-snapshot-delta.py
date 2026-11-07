import gzip
import hashlib
import json
import sys
from pathlib import Path

image, index = map(Path, sys.argv[1:3])
base = json.loads(index.read_text(encoding='utf-8-sig'))
target = json.loads(image.with_suffix('.img.json').read_text(encoding='utf-8-sig'))
if image.stat().st_size != base['size'] or image.stat().st_size != target['size']:
    raise RuntimeError('Delta size mismatch')
records = []
h = hashlib.sha256()
delta = image.with_suffix('.delta.gz')
with image.open('rb') as reader, gzip.open(delta,'wb',compresslevel=1) as writer:
    for position, expected in enumerate(base['chunks']):
        block = reader.read(base['chunk_size'])
        h.update(block)
        if hashlib.sha256(block).hexdigest() != expected:
            writer.write(block)
            records.append({'offset':position*base['chunk_size'],'size':len(block)})
    if reader.read(1) or h.hexdigest() != target['sha256']:
        raise RuntimeError('Target snapshot drift')
record = {'base_sha256':base['sha256'],'target_sha256':target['sha256'],
          'size':target['size'],'records':records,'delta_sha256':hashlib.sha256(delta.read_bytes()).hexdigest()}
image.with_suffix('.delta.json').write_text(json.dumps(record))
print('DELTA',len(records),'chunks',delta.stat().st_size,'bytes',flush=True)
