"""Read method-ID references in core APK DEX files; no APK modifications."""
from pathlib import Path
import json
import struct
import zipfile

kit = Path('/home/mkla1111/s9-port-build/port-kit')
work = kit / 'workspace/un1ca/out/target/star2lte/work_dir'

def uleb(data, off):
    for _ in range(5):
        byte = data[off]
        off += 1
        if not byte & 0x80:
            return off
    raise ValueError('invalid DEX ULEB128')

def method_refs(data):
    assert data[:4] == b'dex\n'
    def table(off):
        return struct.unpack_from('<II', data, off)
    strings_n, strings_o = table(56)
    types_n, types_o = table(64)
    protos_n, protos_o = table(72)
    methods_n, methods_o = table(88)
    def string(i):
        assert i < strings_n
        off = struct.unpack_from('<I', data, strings_o + 4 * i)[0]
        off = uleb(data, off)
        stop = data.index(b'\0', off)
        return data[off:stop].decode('utf-8', errors='replace')
    types = [string(struct.unpack_from('<I', data, types_o + 4 * i)[0])
             for i in range(types_n)]
    selected = {i for i, t in enumerate(types) if t.startswith(
        ('Lcom/samsung/android/knoxguard/',
         'Lcom/samsung/android/service/RemoteLockControl/KnoxGuard/'))}
    found = set()
    for i in range(methods_n):
        cls, proto, name = struct.unpack_from('<HHI', data, methods_o + 8 * i)
        if cls not in selected:
            continue
        assert proto < protos_n
        _, result, params_off = struct.unpack_from('<III', data, protos_o + 12 * proto)
        params = []
        if params_off:
            count = struct.unpack_from('<I', data, params_off)[0]
            params = [types[struct.unpack_from('<H', data, params_off + 4 + 2 * j)[0]]
                      for j in range(count)]
        found.add(types[cls] + '->' + string(name) + '(' + ''.join(params) + ')' + types[result])
    return found

apks = []
for name in ['SystemUI.apk', 'SecSettings.apk', 'KnoxGuard.apk', 'Settings.apk']:
    apks += list(work.rglob(name))
apks.append(kit / 'workspace/un1ca/out/fw/SM-G965F_PHN/system/system/priv-app/KnoxGuard/KnoxGuard.apk')
report = {}
for apk in sorted(set(apks)):
    refs = set()
    with zipfile.ZipFile(apk) as archive:
        for name in archive.namelist():
            if name.startswith('classes') and name.endswith('.dex'):
                refs |= method_refs(archive.read(name))
    report[str(apk)] = sorted(refs)
    print(apk.name, str(apk.parent), 'KG_REFERENCES', len(refs))
    if apk.name != 'KnoxGuard.apk':
        for ref in sorted(refs):
            print(ref)
path = kit / 'inspect/legacy-kg-apk-references.json'
path.write_text(json.dumps(report, indent=2) + '\n')
print('DEX_API_AUDIT_SAVED', path)
