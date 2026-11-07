"""Export changed raw chunks + exact signed ZIP framing; no private signing key."""
import gzip
import hashlib
import json
import struct
import sys
import zipfile
from pathlib import Path

R = Path('/home/mkla1111/s9-port-build/port-kit/workspace/fresh-g965n')
T = R / 'transport'
T.mkdir(exist_ok=True)
manifest = json.loads((R / 'build-manifest.json').read_text())
chunk_size = 1024 * 1024
for name in (() if '--framing-only' in sys.argv else ('system', 'vendor', 'odm')):
    records = []
    before = hashlib.sha256(); after = hashlib.sha256()
    delta = T / (name + '.delta.gz')
    with (R / 'input' / (name + '.img')).open('rb') as src, (R / 'images' / (name + '.img')).open('rb') as dst, gzip.open(delta, 'wb', compresslevel=1) as out:
        offset = 0
        while a := src.read(chunk_size):
            b = dst.read(len(a)); assert len(a) == len(b)
            before.update(a); after.update(b)
            if a != b:
                out.write(b); records.append({'offset': offset, 'size': len(b)})
            offset += len(a)
        assert not dst.read(1)
    assert before.hexdigest() == manifest['baseline'][name]['sha256']
    assert after.hexdigest() == manifest['payloads'][name]['sha256']
    info = {'size': offset, 'base_sha256': before.hexdigest(), 'target_sha256': after.hexdigest(), 'records': records,
            'delta_sha256': hashlib.sha256(delta.read_bytes()).hexdigest()}
    (T / (name + '.delta.json')).write_text(json.dumps(info))
    print('EXPORT_DELTA', name, len(records), delta.stat().st_size, flush=True)
with (R / 'payload/boot.img').open('rb') as src, gzip.open(T / 'boot.img.gz', 'wb', compresslevel=1) as dst:
    while b := src.read(chunk_size): dst.write(b)

signed = R / 'out/PortKit_OneUI8_Android16_G965N_v4-fresh-sign.zip'
if not signed.exists() or not (R / 'out/release-verification.json').exists():
    print('RAW_DELTAS_READY; rerun after ZIP signing for framing', flush=True)
    raise SystemExit(0)
release = json.loads((R / 'out/release-verification.json').read_text())
payloads = []
with zipfile.ZipFile(signed) as z, signed.open('rb') as src:
    for name in ('boot.img', 'system.new.dat.br', 'vendor.new.dat.br', 'odm.new.dat.br'):
        info = z.getinfo(name)
        assert info.compress_type == zipfile.ZIP_STORED
        src.seek(info.header_offset)
        head = src.read(30)
        assert head[:4] == b'PK\x03\x04'
        name_len, extra_len = struct.unpack_from('<HH', head, 26)
        data_offset = info.header_offset + 30 + name_len + extra_len
        h = hashlib.sha256(); src.seek(data_offset); remaining = info.file_size
        while remaining:
            b = src.read(min(chunk_size, remaining)); assert b
            h.update(b); remaining -= len(b)
        expected = manifest['payloads']['boot']['sha256'] if name == 'boot.img' else manifest['payloads'][name.split('.')[0]]['compressed_sha256']
        assert h.hexdigest() == expected
        payloads.append({'name': name, 'offset': data_offset, 'size': info.file_size, 'sha256': expected})
    cursor = 0; frames = []
    with gzip.open(T / 'zip-framing.gz', 'wb', compresslevel=1) as out:
        for item in sorted(payloads, key=lambda x:x['offset']) + [{'offset': signed.stat().st_size, 'size':0}]:
            size = item['offset'] - cursor; assert size >= 0
            if size:
                src.seek(cursor); remaining = size
                while remaining:
                    b = src.read(min(chunk_size, remaining)); assert b
                    out.write(b); remaining -= len(b)
                frames.append({'offset': cursor, 'size': size})
            cursor = item['offset'] + item['size']
recipe = {'release': release, 'payloads': payloads, 'frames': frames,
          'framing_sha256': hashlib.sha256((T / 'zip-framing.gz').read_bytes()).hexdigest()}
(T / 'zip-recipe.json').write_text(json.dumps(recipe, indent=2))
(T / 'build-manifest.json').write_text(json.dumps(manifest, indent=2))
print('SIGNED_ZIP_FRAMING_READY', (T / 'zip-framing.gz').stat().st_size, flush=True)
