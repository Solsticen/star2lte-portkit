"""Compress immutable OS images as concatenated gzip members with bounded RAM."""
import concurrent.futures
import gzip
import hashlib
import json
import sys
from pathlib import Path

source = Path(sys.argv[1])
destination = source.with_suffix(source.suffix + '.gz')
manifest = json.loads(source.with_suffix(source.suffix + '.json').read_text(encoding='utf-8-sig'))
digest = hashlib.sha256()
with source.open('rb') as reader, destination.open('xb') as writer:
    with concurrent.futures.ThreadPoolExecutor(max_workers=2) as pool:
        pending = []
        while block := reader.read(64 * 1024 * 1024):
            digest.update(block)
            pending.append(pool.submit(gzip.compress, block, compresslevel=1, mtime=0))
            if len(pending) >= 2:
                writer.write(pending.pop(0).result())
        for future in pending:
            writer.write(future.result())
if digest.hexdigest() != manifest['sha256']:
    raise RuntimeError('Snapshot input hash changed')
print(destination, destination.stat().st_size, manifest['sha256'])
