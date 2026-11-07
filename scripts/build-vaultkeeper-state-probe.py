"""Temporary read-only state reporting by the genuine SystemServer caller.

Invokes existing public isInitialized() with its original permission and TA
checks. Logs the boolean result, which MUST be interpreted with backend logs:
false alone can mean a failed query. Does not alter KG logic or secure state.
"""
from pathlib import Path
import hashlib
import json
import re
import shutil
import subprocess
import zipfile

kit = Path('/home/mkla1111/s9-port-build/port-kit')
source = kit / 'inspect/services-before-vk1-probe.jar'
assert hashlib.sha256(source.read_bytes()).hexdigest() == (
    '4dacab1ab03dd19c1498f89de6180234f67ac56fa67d484db0249c94f0977b6f')
apktool = kit / 'workspace/un1ca/out/tools/bin/apktool'
base = kit / 'inspect/services-before-vk1-probe'
if not (base / 'apktool.yml').is_file():
    subprocess.run([str(apktool), 'd', '-r', '-j', '4', str(source), '-o', str(base)], check=True)
target = kit / 'inspect/services-vk1-state-probe'
assert not target.exists()
shutil.copytree(base, target)
f = target / 'smali/com/android/server/VaultKeeperService.smali'
old = f.read_text()
assert 'portkitReportKgVaultState' not in old
pattern = r'^\.method public constructor <init>\(Landroid/content/Context;\)V\n.*?^\.end method'
blocks = re.findall(pattern, old, re.M | re.S)
assert len(blocks) == 1 and blocks[0].count('    return-void') == 1
constructor = blocks[0].replace('    return-void',
    '    invoke-direct {p0}, Lcom/android/server/VaultKeeperService;->portkitReportKgVaultState()V\n\n    return-void')
text, count = re.subn(pattern, lambda _: constructor, old, flags=re.M | re.S)
assert count == 1
extra = '''
.method private portkitReportKgVaultState()V
    .locals 3
    const-string v0, "PORTKIT_VK_STATE_PROBE"
    iget v1, p0, Lcom/android/server/VaultKeeperService;->mServiceSupport:I
    invoke-static {v1}, Ljava/lang/Integer;->toString(I)Ljava/lang/String;
    move-result-object v1
    const-string v2, "SERVICE_SUPPORT="
    invoke-virtual {v2, v1}, Ljava/lang/String;->concat(Ljava/lang/String;)Ljava/lang/String;
    move-result-object v1
    invoke-static {v0, v1}, Landroid/util/Slog;->i(Ljava/lang/String;Ljava/lang/String;)I
    const-string v1, "KnoxGuard"
    invoke-direct {p0, v1}, Lcom/android/server/VaultKeeperService;->portkitReadKgVaultInitialized(Ljava/lang/String;)V
    const-string v1, "KnoxGuard2"
    invoke-direct {p0, v1}, Lcom/android/server/VaultKeeperService;->portkitReadKgVaultInitialized(Ljava/lang/String;)V
    return-void
.end method

.method private portkitReadKgVaultInitialized(Ljava/lang/String;)V
    .locals 4
    :try_start_portkit
    invoke-virtual {p0, p1}, Lcom/android/server/VaultKeeperService;->isInitialized(Ljava/lang/String;)Z
    move-result v0
    new-instance v1, Ljava/lang/StringBuilder;
    invoke-direct {v1}, Ljava/lang/StringBuilder;-><init>()V
    const-string v2, "IS_INITIALIZED_RESULT:"
    invoke-virtual {v1, v2}, Ljava/lang/StringBuilder;->append(Ljava/lang/String;)Ljava/lang/StringBuilder;
    invoke-virtual {v1, p1}, Ljava/lang/StringBuilder;->append(Ljava/lang/String;)Ljava/lang/StringBuilder;
    const-string v2, "="
    invoke-virtual {v1, v2}, Ljava/lang/StringBuilder;->append(Ljava/lang/String;)Ljava/lang/StringBuilder;
    invoke-virtual {v1, v0}, Ljava/lang/StringBuilder;->append(Z)Ljava/lang/StringBuilder;
    invoke-virtual {v1}, Ljava/lang/StringBuilder;->toString()Ljava/lang/String;
    move-result-object v1
    const-string v2, "PORTKIT_VK_STATE_PROBE"
    invoke-static {v2, v1}, Landroid/util/Slog;->i(Ljava/lang/String;Ljava/lang/String;)I
    :try_end_portkit
    .catch Ljava/lang/Throwable; {:try_start_portkit .. :try_end_portkit} :catch_portkit
    return-void
    :catch_portkit
    move-exception v0
    invoke-virtual {v0}, Ljava/lang/Object;->getClass()Ljava/lang/Class;
    move-result-object v0
    invoke-virtual {v0}, Ljava/lang/Class;->getName()Ljava/lang/String;
    move-result-object v0
    const-string v1, "PORTKIT_VK_STATE_PROBE_ERROR"
    invoke-static {v1, v0}, Landroid/util/Slog;->e(Ljava/lang/String;Ljava/lang/String;)I
    return-void
.end method
'''
text += extra
f.write_text(text)
# Prove all original method bodies except the constructor are unchanged.
def methods(s):
    return {b.splitlines()[0]: b for b in re.findall(r'^\.method[^\n]*\n.*?^\.end method', s, re.M | re.S)}
before, after = methods(old), methods(text)
changes = [n for n in before if before[n] != after[n]]
assert changes == ['.method public constructor <init>(Landroid/content/Context;)V']
assert len(after) == len(before) + 2
rebuilt = kit / 'inspect/services-vk1-state-probe-rebuilt.jar'
subprocess.run([str(apktool), 'b', '-j', '8', '-srp', '-o', str(rebuilt), str(target)], check=True)
output = kit / 'inspect/services-vk1-state-probe.jar'
with zipfile.ZipFile(source) as original, zipfile.ZipFile(rebuilt) as built, zipfile.ZipFile(output, 'w') as dest:
    for item in original.infolist():
        assert not re.search(r'META-INF/.*\.(RSA|DSA|EC|SF)$', item.filename, re.I)
        data = built.read(item.filename) if item.filename == 'classes.dex' else original.read(item.filename)
        dest.writestr(item, data)
with zipfile.ZipFile(output) as fresh, zipfile.ZipFile(source) as original:
    assert fresh.testzip() is None
    changed_entries = [n for n in original.namelist() if original.read(n) != fresh.read(n)]
    assert changed_entries == ['classes.dex']
result = {'status': 'DIAGNOSTIC_ONLY_EXCLUDE_FROM_RELEASE',
          'before_sha256': hashlib.sha256(source.read_bytes()).hexdigest(),
          'sha256': hashlib.sha256(output.read_bytes()).hexdigest(),
          'changed_original_methods': changes, 'added_methods': 2,
          'changed_entries': changed_entries,
          'checks_unchanged': ['permission checks', 'JNI and TA checks', 'KG framework/client',
                               'Keystore and lock state'],
          'interpretation': 'False is not proof of unenrolled status; correlate TA result and access-control logs.'}
(kit / 'inspect/services-vk1-state-probe.json').write_text(json.dumps(result, indent=2) + '\n')
print(json.dumps(result, indent=2))
