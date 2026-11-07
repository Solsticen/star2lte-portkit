import hashlib
import json
import shutil
import subprocess
from pathlib import Path
R = Path('/home/mkla1111/s9-port-build/port-kit/workspace/fresh-g965n')
manifest = json.loads((R / 'build-manifest.json').read_text())
for name in ('system', 'vendor', 'odm'):
    path = R / 'payload' / (name + '.new.dat.br')
    encoder = subprocess.Popen(['brotli', '-f', '-q', '4', '-w', '22', '-o', str(path)], stdin=subprocess.PIPE)
    with (R / 'images' / (name + '.img')).open('rb') as src: shutil.copyfileobj(src, encoder.stdin, 65536)
    encoder.stdin.close()
    assert encoder.wait() == 0
    h = hashlib.sha256()
    with path.open('rb') as f:
        while b := f.read(8 * 1024 * 1024): h.update(b)
    manifest['payloads'][name]['compressed_sha256'] = h.hexdigest()
    print('NORMALIZED_BROTLI', name, path.stat().st_size, h.hexdigest(), flush=True)
manifest['brotli'] = {'version': '1.2.0', 'quality': 4, 'lgwin':22, 'size_hint':0, 'mode':'generic'}
(R / 'build-manifest.json').write_text(json.dumps(manifest, indent=2))
