#!/usr/bin/env python3
"""Prepare S9+ RKP hybrid config and honest Fabric unavailable handling."""
from pathlib import Path
import hashlib
import json
import re
import shutil
import subprocess
import zipfile

KIT = Path('/home/mkla1111/s9-port-build/port-kit')
UN1CA = KIT / 'workspace/un1ca'
WORK = UN1CA / 'out/target/star2lte/work_dir'
OUT = KIT / 'inspect/rkp-fabric-fix'
OUT.mkdir(exist_ok=True)
PAYLOAD = OUT / 'payload'
PAYLOAD.mkdir(exist_ok=True)
sha = lambda b: hashlib.sha256(b).hexdigest()
sources = {
    'product-build.prop': ('system/product/etc/build.prop', '9542f9b8235db7008cbd1398fd788dcbdf474a2474d575f7110c06eb8fce0973'),
    'fabric_crypto.rc': ('system/system/etc/init/fabric_crypto.rc', '130d12f9e7ca0871c692f334a72d04a2611ccfd52a7977fded613b5c3698f989'),
    'fabric_crypto_manifest.xml': ('system/system/etc/vintf/manifest/fabric_crypto_manifest.xml', '80eb6bcdc6e743c083c57f15737acf0d6c5af9f48d565e9f805f1c9567ac6c9f'),
    'FabricCryptoLib.jar': ('system/system/framework/FabricCryptoLib.jar', 'd1c0ef04fbc405f3e71af07254b8d6e61d14330caf231d9d59e5a64686b79d4a'),
}
for name, (rel, expected) in sources.items():
    assert sha((WORK / rel).read_bytes()) == expected, name

prop = (WORK / sources['product-build.prop'][0]).read_text()
prop, count = re.subn(r'^remote_provisioning\.tee\.rkp_only=1$',
                     'remote_provisioning.tee.rkp_only=false', prop, flags=re.M)
assert count == 1
(PAYLOAD / 'product-build.prop').write_text(prop)

rc = (WORK / sources['fabric_crypto.rc'][0]).read_text()
assert rc.count('    class main\n') == 1
rc = rc.replace('    class main\n', '    class main\n'
                '    # S9+ has no Fkeymaster backend. Keep Fabric unavailable.\n'
                '    disabled\n    oneshot\n')
(PAYLOAD / 'fabric_crypto.rc').write_text(rc)
(PAYLOAD / 'fabric_crypto_manifest.xml').write_text(
    '<?xml version="1.0" encoding="utf-8"?>\n'
    '<!-- S9+ has no Fabric/Fkeymaster backend; do not advertise a service. -->\n'
    '<manifest version="9.0" type="framework"/>\n')

decoded = OUT / 'lib-decoded'
assert not decoded.exists(), 'Use a new staging directory for another revision'
shutil.copytree(KIT / 'inspect/fabric-lib-decoded', decoded)
f = decoded / 'smali/com/samsung/security/fabric/crypto/FabricCrypto.smali'
text = f.read_text()
start = text.index('.method private declared-synchronized getService(Z)')
end = text.index('.end method', start) + len('.end method')
old = text[start:end]
new = old.replace('    .locals 1\n', '    .locals 3\n', 1)
needle = '    iget-object v0, p0, Lcom/samsung/security/fabric/crypto/FabricCrypto;->mBinder:Lcom/samsung/security/fabric/cryptod/IFabricCryptoService;\n    :try_end_0'
assert new.count(needle) == 1
guard = '''    iget-object v0, p0, Lcom/samsung/security/fabric/crypto/FabricCrypto;->mBinder:Lcom/samsung/security/fabric/cryptod/IFabricCryptoService;

    if-nez v0, :portkit_fabric_available
    new-instance v1, Lcom/samsung/security/fabric/crypto/FabricCryptoException;
    const/4 v2, -0x4
    const-string v0, "Fabric Crypto backend is unavailable on this device"
    invoke-direct {v1, v2, v0}, Lcom/samsung/security/fabric/crypto/FabricCryptoException;-><init>(ILjava/lang/String;)V
    throw v1
    :portkit_fabric_available
    iget-object v0, p0, Lcom/samsung/security/fabric/crypto/FabricCrypto;->mBinder:Lcom/samsung/security/fabric/cryptod/IFabricCryptoService;
    :try_end_0'''
new = new.replace(needle, guard)
assert text[:start] + old + text[end:] == text
f.write_text(text[:start] + new + text[end:])
(OUT / 'getService-before.smali').write_text(old)
(OUT / 'getService-after.smali').write_text(new)
rebuilt = OUT / 'FabricCryptoLib-rebuilt.jar'
r = subprocess.run([str(UN1CA / 'out/tools/bin/apktool'), 'b', '-o', str(rebuilt), str(decoded)],
                   stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
(OUT / 'apktool-build.log').write_bytes(r.stdout)
r.check_returncode()
original = WORK / sources['FabricCryptoLib.jar'][0]
with zipfile.ZipFile(rebuilt) as z:
    dex = z.read('classes.dex')
with zipfile.ZipFile(original) as src, zipfile.ZipFile(PAYLOAD / 'FabricCryptoLib.jar', 'w') as dst:
    for entry in src.infolist():
        dst.writestr(entry, dex if entry.filename == 'classes.dex' else src.read(entry.filename))
with zipfile.ZipFile(original) as a, zipfile.ZipFile(PAYLOAD / 'FabricCryptoLib.jar') as b:
    assert a.namelist() == b.namelist()
    assert all(a.read(n) == b.read(n) for n in a.namelist() if n != 'classes.dex')

report = {'baseline': {n: h for n, (_, h) in sources.items()},
          'candidate': {f.name: sha(f.read_bytes()) for f in PAYLOAD.iterdir()},
          'status': 'PREPARED_RUNTIME_TRIAL_PENDING',
          'fabric_scope': 'Unsupported backend: no autostart/restart/manifest claim; genuine client exception -4 on absent binder; no fake crypto',
          'rkp_scope': 'Authentic AOSP hybrid factory attestation fallback',
          'unchanged_jar_entries_except': 'classes.dex'}
(OUT / 'manifest.json').write_text(json.dumps(report, indent=2) + '\n')
print(json.dumps(report, indent=2))
