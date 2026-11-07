"""Read-only source audit; never installs files or runs Android entry points."""
from pathlib import Path
import hashlib
import json
import re
import subprocess

kit = Path('/home/mkla1111/s9-port-build/port-kit')
stock = kit / 'workspace/un1ca/out/fw/SM-G965F_PHN'
old_smali = kit / 'inspect/g965-services-original/smali/com/android/server/VaultKeeperService.smali'
new_smali = kit / 'inspect/s731-services-original/smali/com/android/server/VaultKeeperService.smali'

def native_methods(path):
    return sorted(line.split(' native ', 1)[1] for line in path.read_text().splitlines()
                  if line.startswith('.method ') and ' native ' in line)

files = [
    'system/system/lib64/libvkjni.so',
    'system/system/lib64/libvkmanager.so',
    'system/system/lib64/vendor.samsung.hardware.security.vaultkeeper@1.0.so',
    'system/system/priv-app/KnoxGuard/KnoxGuard.apk',
    'vendor/bin/vaultkeeperd',
    'vendor/bin/vendor.samsung.hardware.security.vaultkeeper@1.0-service',
    'vendor/lib64/libvkmanager_vendor.so',
    'vendor/lib64/libvkservice.so',
    'vendor/lib64/vendor.samsung.hardware.security.vaultkeeper@1.0.so',
    'vendor/etc/init/vaultkeeper_common.rc',
    'vendor/etc/vintf/manifest/vaultkeeper_manifest.xml',
]
records = {}
for rel in files:
    path = stock / rel
    data = path.read_bytes()
    record = {'sha256': hashlib.sha256(data).hexdigest(), 'size': len(data)}
    if data.startswith(b'\x7fELF'):
        dynamic = subprocess.run(['readelf', '-d', str(path)], check=True,
                                 capture_output=True, text=True).stdout
        record['needed'] = re.findall(r'\(NEEDED\).*\[(.+?)\]', dynamic)
    records[rel] = record
result = {
    'source': str(stock),
    'native_signatures_match': native_methods(old_smali) == native_methods(new_smali),
    'stock_native_signatures': native_methods(old_smali),
    'donor_native_signatures': native_methods(new_smali),
    'files': records,
    'status': 'AUDIT_ONLY_NOT_INSTALLED_NOT_RUNTIME_VERIFIED',
    'remaining': [
        'Check dynamic symbol closure on actual target without running entry points',
        'Verify SELinux contexts and permissions for genuine legacy hardware services',
        'Check legacy KG framework/client Binder and method compatibility',
        'Establish genuine enrollment state through compatible read-only backend',
        'Preserve existing secure state; no fake state or client-integrity bypass',
    ],
}
out = kit / 'inspect/vaultkeeper-stock-audit.json'
out.write_text(json.dumps(result, indent=2) + '\n')
print('NATIVE_SIGNATURES_MATCH', result['native_signatures_match'])
print('NATIVE_METHOD_COUNT', len(result['stock_native_signatures']))
print('AUDITED_SOURCE_FILES', len(records))
print('OUTPUT', out)
