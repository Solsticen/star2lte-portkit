from pathlib import Path
import hashlib,subprocess,zipfile,json
K=Path('/home/mkla1111/s9-port-build/port-kit');R=K/'inspect/phonefarm-consistency';U=K/'workspace/un1ca'
source=K/'inspect/services-legacy-kg-v2-paired.jar'
assert hashlib.sha256(source.read_bytes()).hexdigest()=='76ab39d967a4952314a37dcea8339efb1d1c9fda06977e8eb3f7156f04caac68'
p=R/'services-current-smali/smali/com/android/server/SystemServer.smali';s=p.read_text()
a=s.index('    :try_start_1\n    const-string/jumbo v0, "SatsService"')
b=s.index('    :try_end_1',a)
old=s[a:b]
assert old.count('new-instance v8, Lcom/android/server/SatsService;')==1
assert old.count('ServiceManager;->addService')==1
new='    :try_start_1\n    # Phonefarm has no factory AT backend. Do not construct its retrying consumer.\n    const-string/jumbo v0, "SystemServer"\n\n    const-string v8, "Phonefarm: SAT factory service unsupported"\n\n    invoke-static {v0, v8}, Landroid/util/Slog;->i(Ljava/lang/String;Ljava/lang/String;)I\n'
p.write_text(s[:a]+new+s[b:])
subprocess.run([str(U/'out/tools/bin/apktool'),'b','-j','4',str(R/'services-current-smali'),'-o',str(R/'services-sat-gated-built.jar')],check=True)
with zipfile.ZipFile(source) as orig,zipfile.ZipFile(R/'services-sat-gated-built.jar') as rebuilt,zipfile.ZipFile(R/'services-sat-gated.jar','w') as out:
 for info in orig.infolist():out.writestr(info,rebuilt.read(info.filename) if info.filename=='classes.dex' else orig.read(info.filename))
 out.comment=orig.comment
with zipfile.ZipFile(source) as orig,zipfile.ZipFile(R/'services-sat-gated.jar') as out:
 assert orig.namelist()==out.namelist()
 assert all(orig.read(n)==out.read(n) for n in orig.namelist() if n!='classes.dex')
report={'source_sha256':hashlib.sha256(source.read_bytes()).hexdigest(),'after_sha256':hashlib.sha256((R/'services-sat-gated.jar').read_bytes()).hexdigest(),'scope':'Only SystemServer SAT consumer startup block; no substitute service. All other archive entries, including KG classes2.dex, byte-identical.'}
(R/'services-sat-gate.json').write_text(json.dumps(report,indent=2));print(json.dumps(report,indent=2))
