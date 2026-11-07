"""Stage the authentic S10 KG Vault SDK into the additive S9 port SDK.

Offline only. Original secure calls and first_api_level selection stay intact.
No framework is installed and no secure-state method is executed.
"""
from pathlib import Path
import hashlib
import json
import re
import shutil
import subprocess
import zipfile

k = Path('/home/mkla1111/s9-port-build/port-kit')
source_jar = k/'inspect/s10-stock/framework.jar'
source_sha = 'edcef646ef1b7d88c900759ffec7823e495d5119715f0c6a58785ed897f6cbed'
assert hashlib.sha256(source_jar.read_bytes()).hexdigest() == source_sha
base = k/'inspect/framework-legacy-kg-candidate'
target = k/'inspect/framework-s10-kg-sdk-candidate'
assert not target.exists()
shutil.copytree(base, target)
sources = list((k/'inspect/s10-stock/framework-decoded').glob(
    'smali*/com/samsung/android/service/RemoteLockControl/KnoxGuard/*.smali'))
assert len(sources) == 6
destination = next(target.glob('smali*/com/samsung/android/service/RemoteLockControl/KnoxGuard'))
records = []
for source in sources:
    out = destination/source.name
    assert out.exists()
    shutil.copyfile(source, out)
    records.append({'class': source.name,
                    'source_sha256': hashlib.sha256(source.read_bytes()).hexdigest()})

# S10 keeps every old completeLocking overload, but exposes setLockscreenData
# with an additional Bundle. Keep the old six-argument SDK signature as a
# null-Bundle call to the genuine S10 implementation, preserving its errors.
manager = destination/'KnoxGuardVaultManager.smali'
text = manager.read_text()
old_sig = 'setLockscreenData(Ljava/lang/String;Ljava/lang/String;Ljava/lang/String;Ljava/lang/String;ZZ)Z'
assert old_sig not in text
new_sig = 'setLockscreenData(Ljava/lang/String;Ljava/lang/String;Ljava/lang/String;Ljava/lang/String;ZZLandroid/os/Bundle;)Z'
assert new_sig in text
wrapper = '.method public blacklist '+old_sig+'\n    .locals 8\n'
for i in range(7):
    wrapper += f'    move{"-object" if i < 5 else ""} v{i}, p{i}\n'
wrapper += ('    const/4 v7, 0x0\n'
            '    invoke-virtual/range {v0 .. v7}, '
            'Lcom/samsung/android/service/RemoteLockControl/KnoxGuard/KnoxGuardVaultManager;->'
            +new_sig+'\n    move-result v0\n    return v0\n.end method\n')
manager.write_text(text+'\n'+wrapper)
assert manager.read_text().startswith(text)

def signatures(t):
    return set(re.findall(r'^\.method[^\n]* (\S+\([^\n]*\)\S+)$', t, re.M))
for source in base.glob('smali*/com/samsung/android/service/RemoteLockControl/KnoxGuard/*.smali'):
    assert signatures(source.read_text()) <= signatures((destination/source.name).read_text()), source.name

sdk = manager.read_text()
select = re.search(r'^\.method[^\n]* setIsSupportKg2\(\)V\n.*?^\.end method',
                   sdk, re.M | re.S)[0]
assert 'first_api_level:I' in select and 'const/16 v1, 0x1d' in select and 'if-lt' in select
old_data = next(base.glob('smali*/com/samsung/android/service/RemoteLockControl/KnoxGuard/KnoxGuardVaultManager$KGVaultData.smali')).read_text()
new_data = (destination/'KnoxGuardVaultManager$KGVaultData.smali').read_text()
uid = '.field static final whitelist serialVersionUID:J = 0x1b8ffafbd1fffc41L'
assert uid in old_data and uid in new_data
old_fields = set(re.findall(r'^\.field[^\n]* (\S+:[^\s=]+)', old_data, re.M))
new_fields = set(re.findall(r'^\.field[^\n]* (\S+:[^\s=]+)', new_data, re.M))
assert old_fields <= new_fields

tool = k/'workspace/un1ca/out/tools/bin/apktool'
built = k/'inspect/framework-s10-kg-sdk-built.jar'
subprocess.run([str(tool), 'b', '-j', '4', str(target), '-o', str(built)], check=True)
original = k/'workspace/un1ca/out/target/star2lte/work_dir/system/system/framework/framework.jar'
assert hashlib.sha256(original.read_bytes()).hexdigest() == 'b697cde03be46231e81f551322b14922dcd40fe8d5c7edbe0fdd4bd10884f894'
dex = next(part for part in manager.parts if part.startswith('smali'))
entry = 'classes.dex' if dex == 'smali' else dex.replace('smali_', '')+'.dex'
assert entry == 'classes6.dex'
paired = k/'inspect/framework-s10-kg-sdk-paired.jar'
with zipfile.ZipFile(original) as orig, zipfile.ZipFile(built) as updated, zipfile.ZipFile(paired, 'w') as out:
    for item in orig.infolist():
        out.writestr(item, updated.read(item.filename) if item.filename == entry else orig.read(item.filename))
with zipfile.ZipFile(original) as orig, zipfile.ZipFile(paired) as result:
    assert orig.namelist() == result.namelist()
    for name in orig.namelist():
        if name != entry:
            assert orig.read(name) == result.read(name), name
report = {'status': 'OFFLINE_S10_KG_SDK_NOT_FOR_FLASH',
          'source': {'serial': 'RF8M31W913R', 'model': 'SM-G973F',
                     'build': 'G973FXXSGHWC1', 'framework_sha256': source_sha},
          'copied_classes': records,
          'adaptations': ['One additive six-argument setLockscreenData wrapper passes null Bundle to authentic seven-argument implementation'],
          'secure_state_selection': 'Authentic first_api_level >=29 selects KG2; actual S9+ launch API26 selects KG1',
          'serialization': 'Original serialVersionUID and all original data fields preserved; added customer app name/package fields',
          'jar_changed_entry': entry,
          'candidate': str(paired), 'candidate_sha256': hashlib.sha256(paired.read_bytes()).hexdigest(),
          'gates_pending': ['Member/access checks', 'Receiver and reflected netd contracts',
                            'APK/current data compatibility', 'Paired payload/rollback',
                            'Secure backend and normal Android runtime']}
(k/'inspect/s10-kg-sdk-candidate.json').write_text(json.dumps(report, indent=2)+'\n')
print(json.dumps(report, indent=2))
