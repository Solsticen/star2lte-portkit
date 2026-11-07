"""Mirror VPS signed ZIP byte for byte from local images and authenticated deltas."""
import gzip
import hashlib
import json
import shutil
import sys
import zipfile
from pathlib import Path
import brotli

R = Path(sys.argv[1])
T = R / 'transport'
P = R / 'local-payload'
P.mkdir(exist_ok=True)
encoding_only = '--encode-only' in sys.argv

def digest(path):
    h = hashlib.sha256()
    with path.open('rb') as f:
        while b := f.read(8 * 1024 * 1024): h.update(b)
    return h.hexdigest()

manifest = json.loads((T / 'build-manifest.json').read_text())
for name in (() if '--zip-only' in sys.argv else ('system', 'vendor', 'odm')):
    source = R / 'baseline' / (name + '.img')
    target = P / (name + '.img')
    info = json.loads((T / (name + '.delta.json')).read_text())
    assert digest(source) == info['base_sha256']
    assert digest(T / (name + '.delta.gz')) == info['delta_sha256']
    if not target.exists() or digest(target) != info['target_sha256']:
        shutil.copyfile(source, target)
        with gzip.open(T / (name + '.delta.gz'), 'rb') as src, target.open('r+b') as dst:
            previous = 0
            for entry in info['records']:
                assert previous <= entry['offset'] and entry['offset'] + entry['size'] <= info['size']
                b = src.read(entry['size']); assert len(b) == entry['size']
                dst.seek(entry['offset']); dst.write(b)
                previous = entry['offset'] + entry['size']
            assert not src.read(1)
    assert target.stat().st_size == info['size'] and digest(target) == info['target_sha256']
    # Same Brotli version/settings as the VPS CLI. Process calls do not flush.
    compressed = P / (name + '.new.dat.br')
    if not compressed.exists() or (not encoding_only and digest(compressed) != manifest['payloads'][name]['compressed_sha256']):
        compressor = brotli.Compressor(mode=brotli.MODE_GENERIC, quality=4, lgwin=22)
        with target.open('rb') as src, compressed.open('wb') as dst:
            while b := src.read(65536): dst.write(compressor.process(b))
            dst.write(compressor.finish())
    if not encoding_only:
        assert digest(compressed) == manifest['payloads'][name]['compressed_sha256'], 'Brotli stream differs from server: ' + name
    print('LOCAL_PAYLOAD_ENCODED_AWAITING_SERVER_HASH' if encoding_only else 'LOCAL_PAYLOAD_PASS', name, compressed.stat().st_size, flush=True)
with gzip.open(T / 'boot.img.gz', 'rb') as src, (P / 'boot.img').open('wb') as dst:
    shutil.copyfileobj(src, dst)
assert digest(P / 'boot.img') == manifest['payloads']['boot']['sha256']
if encoding_only: raise SystemExit(0)
recipe = json.loads((T / 'zip-recipe.json').read_text())
assert digest(T / 'zip-framing.gz') == recipe['framing_sha256']
output = R / Path(recipe['release']['zip']).name
with output.open('wb') as dst:
    dst.truncate(recipe['release']['size'])
    for item in recipe['payloads']:
        source = P / item['name']
        assert source.stat().st_size == item['size'] and digest(source) == item['sha256']
        dst.seek(item['offset'])
        with source.open('rb') as src: shutil.copyfileobj(src, dst, 8 * 1024 * 1024)
    with gzip.open(T / 'zip-framing.gz', 'rb') as src:
        for frame in recipe['frames']:
            dst.seek(frame['offset']); remaining = frame['size']
            while remaining:
                b = src.read(min(8 * 1024 * 1024, remaining)); assert b
                dst.write(b); remaining -= len(b)
        assert not src.read(1)
assert digest(output) == recipe['release']['sha256']
with zipfile.ZipFile(output) as z: assert z.testzip() is None
output.with_suffix('.zip.sha256').write_text(recipe['release']['sha256'] + '  ' + output.name + '\n')
print('EXACT_SIGNED_ZIP_MIRROR_PASS', output, flush=True)
