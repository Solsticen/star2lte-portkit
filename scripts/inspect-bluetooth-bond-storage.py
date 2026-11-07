"""Inspect OS binaries only; never read or print stored radio keys."""
from pathlib import Path
import hashlib, re, subprocess

k = Path('/home/mkla1111/s9-port-build/port-kit')
o = k / 'inspect/bluetooth-restore-20261008'
p = o / 'libbluetooth_jni-legacy-controller-v5.so'
b = p.read_bytes()
assert hashlib.sha256(b).hexdigest() == '03d60ed52c8f52671309903962427ef2311119b462d9660661008cfa02ff7d89'
print('NATIVE_STORAGE_STRINGS')
for m in re.finditer(rb'[\x20-\x7e]{5,}\x00', b):
    text = m.group()[:-1].decode()
    if re.search(r'keyiv|keystore|vaultkeeper|encrypt.*key|key.*encrypt|vkSupport|niap|encrypt.*support', text, re.I):
        print(hex(m.start()), text[:240])
print('APK_PATHS')
for p in (o / 'apex-files-before').rglob('*.apk'):
    print(p, p.stat().st_size)
print('DYNAMIC_STORAGE_SYMBOLS')
r = subprocess.run(['llvm-nm', '-D', '-C', str(o / 'libbluetooth_jni-legacy-controller-v5.so')],
                   capture_output=True, text=True, check=True)
for line in r.stdout.splitlines():
    if re.search(r'keystore|VaultKeeper|keyiv|encrypt|decrypt|niap', line, re.I):
        print(line[:260])
print('JAVA_KEYSTORE_CALLERS')
smali = o / 'bluetooth-apk-storage/smali'
for file in sorted(smali.rglob('*.smali')):
    if 'bluetoothkeystore' not in str(file).lower() and file.name != 'AdapterService.smali':
        continue
    lines = file.read_text().splitlines()
    indices = set()
    for n, line in enumerate(lines):
        if re.search(r'niap|vaultkeeper|KEY_ALIAS|AndroidKeyStore|keystore.*(prop|support)|isDeviceEncrypted|isEncrypted|KeystoreService;->start', line, re.I):
            indices.update(range(max(0, n-3), min(len(lines), n+4)))
    if indices:
        print('FILE', file.relative_to(smali))
        for n in sorted(indices):
            print(str(n+1) + ': ' + lines[n])
