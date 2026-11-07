"""Add explicit receiver flags and verified network readback to offline pair."""
from pathlib import Path
import hashlib
import json
import re
import shutil
import subprocess
import zipfile

k = Path('/home/mkla1111/s9-port-build/port-kit')
base = k/'inspect/services-legacy-kg-candidate'
out = k/'inspect/services-legacy-kg-v2-candidate'
assert not out.exists()
shutil.copytree(base, out)
legacy = out/'smali_classes2/com/samsung/android/knoxguard/service/legacy'
service = legacy/'KnoxGuardService.smali'
text = service.read_text()
pattern = (r'invoke-virtual \{([^}]+)\}, Landroid/content/Context;->'
           r'registerReceiver\(Landroid/content/BroadcastReceiver;Landroid/content/IntentFilter;\)Landroid/content/Intent;')
replacement = (r'invoke-static {\1}, Lcom/samsung/android/knoxguard/service/legacy/'
               r'LegacyKgReceiverBridge;->register(Ljava/lang/Object;Ljava/lang/Object;Ljava/lang/Object;)V')
updated, count = re.subn(pattern, replacement, text)
assert count == 5, count
# Original return values were discarded at each call site.
for match in re.finditer(pattern, text):
    assert not text[match.end():].lstrip().startswith('move-result')
service.write_text(updated)
for name, root in [('LegacyKgNetworkBridge', 'kg-network-bridge-readback'),
                   ('LegacyKgReceiverBridge', 'kg-receiver-bridge')]:
    source = k/'inspect'/root/'decoded/smali/com/samsung/android/knoxguard/service/legacy'/(name+'.smali')
    assert source.exists()
    shutil.copyfile(source, legacy/(name+'.smali'))

# Preserve every existing modern method and genuine legacy integrity helper.
for name in ['KnoxGuardSeService.smali']:
    original = next(base.glob('smali*/com/samsung/android/knoxguard/service/'+name))
    current = out/original.relative_to(base)
    assert current.read_bytes() == original.read_bytes()
for name in ['utils/IntegrityUtil.smali', 'utils/Utils.smali']:
    assert (legacy/name).read_bytes() == (base/'smali_classes2/com/samsung/android/knoxguard/service/legacy'/name).read_bytes()

tool = k/'workspace/un1ca/out/tools/bin/apktool'
built = k/'inspect/services-legacy-kg-v2-built.jar'
subprocess.run([str(tool), 'b', '-j', '4', str(out), '-o', str(built)], check=True)
source = k/'inspect/services-keystore-protected.jar'
expected = '4dacab1ab03dd19c1498f89de6180234f67ac56fa67d484db0249c94f0977b6f'
assert hashlib.sha256(source.read_bytes()).hexdigest() == expected
paired = k/'inspect/services-legacy-kg-v2-paired.jar'
with zipfile.ZipFile(source) as original, zipfile.ZipFile(built) as changed, zipfile.ZipFile(paired, 'w') as final:
    for info in original.infolist():
        final.writestr(info, changed.read('classes2.dex') if info.filename == 'classes2.dex' else original.read(info.filename))
    final.comment = original.comment
with zipfile.ZipFile(source) as original, zipfile.ZipFile(paired) as final:
    assert original.namelist() == final.namelist()
    assert all(original.read(name) == final.read(name) for name in original.namelist() if name != 'classes2.dex')
report = {'status': 'OFFLINE_KG_SERVICE_V2_NOT_FOR_FLASH',
          'source_sha256': expected,
          'candidate': str(paired), 'candidate_sha256': hashlib.sha256(paired.read_bytes()).hexdigest(),
          'receiver_calls_adapted': count,
          'receiver_contract': 'Explicit RECEIVER_EXPORTED preserves original Android10 implicit exported behavior; filters/permissions unchanged',
          'network_contract': 'Original UID/table/priority/family order; exact before/after rule-count verification; errors propagated',
          'security_helpers': 'Original legacy integrity helpers and current modern policy/TA methods unchanged from v1',
          'required_framework': 'framework-s10-kg-sdk-paired.jar',
          'pending_gates': ['Member/access/reflection', 'Receiver and netd normal Android runtime',
                            'Original APK/current data compatibility', 'Paired payload/rollback',
                            'Real secure backend validation']}
(k/'inspect/legacy-kg-service-v2-candidate.json').write_text(json.dumps(report, indent=2)+'\n')
print(json.dumps(report, indent=2))
