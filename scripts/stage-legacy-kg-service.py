"""Offline paired frontend candidate. No device installation or activation.

The original S9 frontend is isolated in a namespace, preserving its signature,
permission and VaultKeeper checks. Existing modern policy/TA methods remain
byte identical. This candidate is not releasable until all listed gates pass.
"""
from pathlib import Path
import hashlib, json, re, shutil, subprocess, zipfile

k = Path('/home/mkla1111/s9-port-build/port-kit')
tool = k/'workspace/un1ca/out/tools/bin/apktool'
source = k/'inspect/services-keystore-protected.jar'
expected = '4dacab1ab03dd19c1498f89de6180234f67ac56fa67d484db0249c94f0977b6f'
assert hashlib.sha256(source.read_bytes()).hexdigest() == expected
base = k/'inspect/services-before-legacy-kg'
if not (base/'apktool.yml').exists():
    subprocess.run([str(tool), 'd', '-r', '-j', '4', str(source), '-o', str(base)], check=True)
out = k/'inspect/services-legacy-kg-candidate'
assert not out.exists(), 'Preserve existing candidate and audit before rerunning'
shutil.copytree(base, out)

def only(root, name):
    matches = list(root.rglob(name))
    assert len(matches) == 1, (name, len(matches))
    return matches[0]

def methods(text):
    return {b.splitlines()[0].split()[-1]: b for b in
            re.findall(r'^\.method[^\n]*\n.*?^\.end method', text, re.M|re.S)}

service = only(out, 'KnoxGuardSeService.smali')
before = service.read_text()
modern = methods(before)
oldroot = k/'inspect/g965-services-original'
oldfiles = list(oldroot.glob('smali*/com/samsung/android/knoxguard/service/**/*.smali'))
assert len(oldfiles) == 7, len(oldfiles)
oldprefix = 'Lcom/samsung/android/knoxguard/service/'
newprefix = 'Lcom/samsung/android/knoxguard/service/legacy/'
mapping = {}
for p in oldfiles:
    desc = re.search(r'^\.class[^\n]* (L[^;]+;)$', p.read_text(), re.M)[1]
    mapping[desc] = desc.replace(oldprefix, newprefix, 1)
destination = next(parent for parent in service.parents if parent.name.startswith('smali'))
staged = []
for p in oldfiles:
    text = p.read_text()
    for original, replacement in sorted(mapping.items(), key=lambda item: -len(item[0])):
        text = text.replace(original, replacement)
    desc = re.search(r'^\.class[^\n]* (L[^;]+;)$', text, re.M)[1]
    if p.name == 'KnoxGuardService.smali':
        original_call = ('invoke-interface {v0, v1, v2, p1}, '
                         'Landroid/os/INetworkManagementService;->setKnoxGuardExemptRule(ZLjava/lang/String;I)V')
        replacement = ('iget-object v0, p0, '+desc+'->mContext:Landroid/content/Context;\n\n'
                       '    invoke-static {v0, v1, v2, p1}, '+newprefix+
                       'LegacyKgNetworkBridge;->setKnoxGuardExemptRule(Ljava/lang/Object;ZLjava/lang/String;I)V')
        assert text.count(original_call) == 1
        text = text.replace(original_call, replacement)
        original_call = ('invoke-interface {v0, v6, v7, v2}, '
                         'Landroid/os/INetworkManagementService;->setKnoxGuardExemptRule(ZLjava/lang/String;I)V')
        replacement = ('iget-object v0, p0, '+desc+'->mContext:Landroid/content/Context;\n\n'
                       '    invoke-static {v0, v6, v7, v2}, '+newprefix+
                       'LegacyKgNetworkBridge;->setKnoxGuardExemptRule(Ljava/lang/Object;ZLjava/lang/String;I)V')
        assert text.count(original_call) == 1
        text = text.replace(original_call, replacement)
    target = destination/(desc[1:-1]+'.smali')
    assert not target.exists()
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(text)
    staged.append(str(target.relative_to(out)))

bridge = k/'inspect/kg-network-bridge-candidate/decoded/smali/com/samsung/android/knoxguard/service/legacy/LegacyKgNetworkBridge.smali'
assert bridge.exists()
shutil.copy2(bridge, destination/'com/samsung/android/knoxguard/service/legacy/LegacyKgNetworkBridge.smali')
legacyclass = newprefix+'KnoxGuardService;'
legacyfile = destination/'com/samsung/android/knoxguard/service/legacy/KnoxGuardService.smali'
legacy = methods(legacyfile.read_text())
sdk = only(k/'inspect/framework-legacy-kg-candidate', 'IKnoxGuardManager.smali')
contract = methods(sdk.read_text())
delegates = sorted(set(legacy)&set(contract))
assert len(delegates) == 24, len(delegates)

def delegate(sig):
    params = re.search(r'\((.*?)\)', sig)[1]
    types = re.findall(r'\[*L[^;]+;|\[*[ZBIJSFDC]', params)
    assert ''.join(types) == params
    slots = sum(2 if t in ('J', 'D') else 1 for t in types)
    body = f'.method public final {sig}\n    .locals {max(slots+1, 2)}\n'
    body += ('    move-object/from16 v0, p0\n'
             '    iget-object v0, v0, Lcom/samsung/android/knoxguard/service/KnoxGuardSeService;'
             '->mLegacyKg:'+legacyclass+'\n')
    register = 1
    for typ in types:
        kind = '-wide' if typ in ('J', 'D') else '-object' if typ.startswith(('L', '[')) else ''
        body += f'    move{kind}/from16 v{register}, p{register}\n'
        register += 2 if typ in ('J', 'D') else 1
    body += f'    invoke-virtual/range {{v0 .. v{slots}}}, {legacyclass}->{sig}\n'
    result = sig.split(')',1)[1]
    if result == 'V': body += '    return-void\n'
    else:
        kind = '-object' if result.startswith(('L','[')) else '-wide' if result in ('J','D') else ''
        body += f'    move-result{kind} v0\n    return{kind} v0\n'
    return body+'.end method'

after = before.replace('# instance fields', '# instance fields\n.field private final mLegacyKg:'+legacyclass+'\n', 1)
assert after != before
ctor = '''.method public constructor <init>(Landroid/content/Context;)V
    .locals 1
    invoke-direct {p0}, Lcom/samsung/android/knoxguard/IKnoxGuardManager$Stub;-><init>()V
    const/4 v0, 0x0
    iput-object v0, p0, Lcom/samsung/android/knoxguard/service/KnoxGuardSeService;->mConnectivityManagerService:Landroid/net/ConnectivityManager;
    sput-object p1, Lcom/samsung/android/knoxguard/service/KnoxGuardSeService;->mContext:Landroid/content/Context;
    new-instance v0, Lcom/samsung/android/knoxguard/service/legacy/KnoxGuardService;
    invoke-direct {v0, p1}, Lcom/samsung/android/knoxguard/service/legacy/KnoxGuardService;-><init>(Landroid/content/Context;)V
    iput-object v0, p0, Lcom/samsung/android/knoxguard/service/KnoxGuardSeService;->mLegacyKg:Lcom/samsung/android/knoxguard/service/legacy/KnoxGuardService;
    return-void
.end method'''
assert '<init>(Landroid/content/Context;)V' in modern
after = after.replace(modern['<init>(Landroid/content/Context;)V'], ctor, 1)
for sig in delegates:
    if sig in modern: after = after.replace(modern[sig], delegate(sig), 1)
    else: after += '\n\n'+delegate(sig)+'\n'
service.write_text(after)
updated = methods(after)
preserved = sorted(set(contract)&set(modern)-set(delegates))
assert len(preserved) == 31, len(preserved)
assert all(updated[s] == modern[s] for s in preserved)
assert {'isKGAllowADB()Z','isKGAllowDO()Z','isVpnExceptionRequired()Z'} <= set(preserved)
# Stock integrity/permission code is changed only by class namespace relocation.
for name in ['IntegrityUtil.smali', 'Utils.smali']:
    originals = list(oldroot.glob('smali*/com/samsung/android/knoxguard/service/utils/'+name))
    assert len(originals) == 1
    original = originals[0].read_text()
    for a,b in sorted(mapping.items(), key=lambda item: -len(item[0])): original = original.replace(a,b)
    assert only(out/'smali_classes2/com/samsung/android/knoxguard/service/legacy', name).read_text() == original

jar = k/'inspect/services-legacy-kg-candidate-built.jar'
subprocess.run([str(tool),'b','-j','4',str(out),'-o',str(jar)],check=True)
paired = k/'inspect/services-legacy-kg-candidate-paired.jar'
with zipfile.ZipFile(source) as original, zipfile.ZipFile(jar) as built, zipfile.ZipFile(paired,'w') as final:
    assert 'classes2.dex' in original.namelist() and 'classes2.dex' in built.namelist()
    for info in original.infolist():
        content = built.read('classes2.dex') if info.filename == 'classes2.dex' else original.read(info.filename)
        final.writestr(info, content)
    final.comment = original.comment
with zipfile.ZipFile(source) as original, zipfile.ZipFile(paired) as final:
    assert original.namelist() == final.namelist()
    assert all(original.read(name) == final.read(name) for name in original.namelist() if name != 'classes2.dex')
result = {'status':'OFFLINE_PAIRED_FRONTEND_CANDIDATE_NOT_FOR_FLASH',
          'base_services_sha256': expected, 'candidate_sha256': hashlib.sha256(paired.read_bytes()).hexdigest(),
          'repacked_dex_only':'classes2.dex; every other entry byte identical',
          'legacy_namespaced_classes': staged, 'original_legacy_methods_delegated':delegates,
          'modern_policy_and_TA_methods_byte_identical':preserved,
          'legacy_signature_permission_and_state_checks':'namespace-only unchanged',
          'required_pair':'additive legacy SDK plus unmodified platform-signed G965F KG APK',
          'pending_gates':['full field/member and reflected network API resolution',
                           'network operation return-value/readback semantics',
                           'Android16 receiver registration contract',
                           'original APK/current data compatibility',
                           'APK signature and complete paired payload/recovery rollback gates',
                           'real secure backend and normal Android runtime; no release ZIP']}
(k/'inspect/legacy-kg-service-candidate.json').write_text(json.dumps(result,indent=2)+'\n')
print(json.dumps(result,indent=2))
