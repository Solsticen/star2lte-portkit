import hashlib
import zipfile
from pathlib import Path
root = Path.cwd()
out = root / 'outputs/debug-20261007/fresh-flash'
for label, path in [('Duhan',root/'outputs/DuhanROM_V4.3-phonefarm-MVP-v2.zip'),
                    ('UN1CA',Path('C:/Users/white/Downloads/UN1CA_3.2.0-null_25691001_star2lte-sign (1).zip'))]:
    if not path.exists(): continue
    with zipfile.ZipFile(path) as z:
        print(label, path.stat().st_size)
        for item in z.infolist():
            if 'update-binary' not in item.filename: continue
            data = z.read(item)
            print(item.filename,len(data),data[:32].hex(),hashlib.sha256(data).hexdigest())
            (out / (label + '-' + item.filename.split('/')[-1])).write_bytes(data)
