#!/usr/bin/env python3
"""Restore donor Keystore protection for two SP methods; keep all other patches."""
from pathlib import Path
import hashlib
import json
import re
import shutil
import subprocess
import zipfile

kit = Path('/home/mkla1111/s9-port-build/port-kit')
root = kit / 'workspace/un1ca'
original = kit / 'inspect/s731-services-original/smali/com/android/server/locksettings/SyntheticPasswordManager.smali'
decoded = root / 'out/target/star2lte/apktool/system/framework/services.jar'
target = kit / 'inspect/services-keystore-protected'
if not target.exists():
    shutil.copytree(decoded, target)
file = target / 'smali/com/android/server/locksettings/SyntheticPasswordManager.smali'
source = original.read_text()
current = file.read_text()
methods = ['createSpBlob(Ljava/lang/String;[B[BJ)[B', 'decryptSpBlob(Ljava/lang/String;[B[B)[B']
manifest = {'methods': {}}
export = kit / 'inspect/sp-keystore-methods'
export.mkdir(exist_ok=True)
for signature in methods:
    pattern = r'^\.method[^\n]* ' + re.escape(signature) + r'\n.*?^\.end method'
    donor = re.findall(pattern, source, re.M | re.S)
    before = re.findall(pattern, current, re.M | re.S)
    assert len(donor) == len(before) == 1, signature
    assert 'Ljava/security/KeyStore;' in donor[0]
    assert 'Ljava/security/KeyStore;' not in before[0] or before[0] == donor[0], 'Unexpected input method'
    current, count = re.subn(pattern, lambda _: donor[0], current, flags=re.M | re.S)
    assert count == 1
    body = donor[0].split('\n', 1)[1].rsplit('.end method', 1)[0]
    name = signature.split('(')[0] + '.smali-body'
    raw = body.encode()
    (export / name).write_bytes(raw)
    manifest['methods'][name] = hashlib.sha256(raw).hexdigest()
file.write_text(current)
apktool = root / 'out/tools/bin/apktool'
rebuilt = kit / 'inspect/services-keystore-rebuilt.jar'
subprocess.run([str(apktool), 'b', '-j', '8', '-srp', '-o', str(rebuilt), str(target)], check=True)
installed = root / 'out/target/star2lte/work_dir/system/system/framework/services.jar'
assert hashlib.sha256(installed.read_bytes()).hexdigest() == 'cf488f219e11d5bf7fbd778157f8b4a7ba918759e41b538d2b185026f17ba34a'
output = kit / 'inspect/services-keystore-protected.jar'
with zipfile.ZipFile(rebuilt) as fresh, zipfile.ZipFile(installed) as old, zipfile.ZipFile(output, 'w') as new:
    dexes = [n for n in fresh.namelist() if re.fullmatch(r'classes\d*\.dex', n)]
    assert set(dexes) == {'classes.dex', 'classes2.dex'}, dexes
    for item in old.infolist():
        assert not re.search(r'META-INF/.*\.(RSA|DSA|EC|SF)$', item.filename, re.I), 'Signed JAR needs proper re-signing'
        # Both restored methods are in smali/ (classes.dex). Keep classes2.dex
        # and every other original entry byte-for-byte.
        data = fresh.read(item.filename) if item.filename == 'classes.dex' else old.read(item.filename)
        new.writestr(item, data)
with zipfile.ZipFile(output) as new, zipfile.ZipFile(installed) as old:
    assert new.testzip() is None
    changes = [n for n in old.namelist() if old.read(n) != new.read(n)]
    assert changes == ['classes.dex'], changes
manifest['jar_sha256'] = hashlib.sha256(output.read_bytes()).hexdigest()
manifest['changed_entries'] = changes
(kit / 'inspect/services-keystore-protected.json').write_text(json.dumps(manifest, indent=2))
print(json.dumps(manifest, indent=2))
