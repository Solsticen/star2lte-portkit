import hashlib,json
from pathlib import Path
R=Path('/home/mkla1111/s9-port-build/port-kit/workspace/fresh-g965n')
m=json.loads((R/'build-manifest.json').read_text())
for name in ('system','vendor','odm'):
    h=hashlib.sha256()
    with (R/'payload'/(name+'.new.dat.br')).open('rb') as f:
        while b:=f.read(8*1024*1024):h.update(b)
    m['payloads'][name]['compressed_sha256']=h.hexdigest()
    print('COMPRESSED_HASH',name,h.hexdigest(),flush=True)
m['brotli']={'version':'1.2.0','quality':4,'lgwin':22,'size_hint':0,'mode':'generic'}
(R/'build-manifest.json').write_text(json.dumps(m,indent=2))
