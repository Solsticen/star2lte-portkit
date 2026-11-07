"""Reconstruct a previous full OTA image and index chunks for measured deltas."""
import hashlib
import json
import subprocess
import sys
import zipfile
from pathlib import Path

root = Path('/home/mkla1111/s9-port-build/port-kit/workspace/fresh-g965n')
out = root / 'delta-base'
out.mkdir(exist_ok=True)
archive = Path(sys.argv[1])
name = sys.argv[2]
chunk = 1024 * 1024
image = out / (name + '.img')
with zipfile.ZipFile(archive) as z:
    lines = z.read(name + '.transfer.list').decode().splitlines()
    if lines[0] not in ('3','4'):
        raise RuntimeError('Unsupported transfer version')
    commands = lines[4:]
    extent_end = 0
    for line in commands:
        fields = line.split()
        if fields[0] not in ('new','zero','erase'):
            raise RuntimeError('Not a full OTA: ' + line)
        ranges = list(map(int, fields[1].split(',')))
        if ranges[0] != len(ranges) - 1:
            raise RuntimeError('Bad ranges')
        extent_end = max(extent_end, *ranges[2::2])
    size = {'system':9961472000,'vendor':1363148800,'odm':734003200}[name]
    if extent_end * 4096 > size:
        raise RuntimeError('Baseline image overflow')
    compressed = out / (name + '.new.dat.br')
    with z.open(name + '.new.dat.br') as reader, compressed.open('wb') as writer:
        while block := reader.read(8 * chunk):
            writer.write(block)
process = subprocess.Popen(['brotli','-d','-c',str(compressed)], stdout=subprocess.PIPE)
with image.open('wb') as writer:
    writer.truncate(size)
    for line in commands:
        action, encoded = line.split()
        ranges = list(map(int, encoded.split(',')))[1:]
        for start, end in zip(ranges[::2], ranges[1::2]):
            remaining = (end - start) * 4096
            if action == 'new':
                writer.seek(start * 4096)
                while remaining:
                    block = process.stdout.read(min(8 * chunk, remaining))
                    if not block:
                        raise RuntimeError('Truncated new.dat')
                    writer.write(block)
                    remaining -= len(block)
if process.stdout.read(1) or process.wait() != 0:
    raise RuntimeError('Bad new.dat length/decoder')
hashes = []
h = hashlib.sha256()
with image.open('rb') as reader:
    while block := reader.read(chunk):
        hashes.append(hashlib.sha256(block).hexdigest())
        h.update(block)
record = {'chunk_size':chunk,'size':size,'sha256':h.hexdigest(),'chunks':hashes,
          'image':str(image),'archive':str(archive)}
(out / (name + '.index.json')).write_text(json.dumps(record))
print(name, size, h.hexdigest(), flush=True)
