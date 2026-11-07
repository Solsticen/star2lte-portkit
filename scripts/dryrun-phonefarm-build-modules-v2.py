from pathlib import Path
import shutil,json,hashlib,re,subprocess
K=Path('/home/mkla1111/s9-port-build/port-kit');U=K/'workspace/un1ca';R=K/'inspect/phonefarm-consistency';C=R/'build-candidates';W=U/'out/target/star2lte/work_dir';D=R/'build-dryrun-v2'
if D.exists():
 assert D.resolve()==R.resolve()/'build-dryrun-v2','Task-only dryrun root required'
else:D.mkdir()
P=C/('z'*23+'_zz_genuine_kg_compat')/'payload'
P.mkdir(parents=True,exist_ok=True)
for n in ['framework.jar','services.jar','KnoxGuard.apk']:shutil.copyfile(K/'inspect/kg-compat-v2-payload'/n,P/n)
P=C/('z'*24+'_phonefarm_consistency')/'payload'
shutil.copyfile(R/'services-bt-gated.jar',P/'system__framework__services.jar')
shutil.copyfile(R/'SystemUI-face-gated.apk',P/'system__system_ext__priv-app__SystemUI__SystemUI.apk')
m=json.loads((R/'manifest-buildcheck.json').read_text());removed=json.loads((R/'build-remove-apks.json').read_text())
paths=set()
for c in m['changes']:
 p=c['path'];paths.add('system'+p if p.startswith(('/system/','/product/')) else p.lstrip('/'))
paths.update(c['build_path'] for c in removed)
paths.update(['system/system/framework/framework.jar','system/system/framework/services.jar','system/system/priv-app/KnoxGuard/KnoxGuard.apk'])
for rel in paths:
 f=W/rel;dst=D/rel
 if f.is_file():dst.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(f,dst)
# Model known earlier property modules, preserving exact existing lines.
for rel in paths:
 f=D/rel
 if f.is_file() and f.name=='build.prop':
  s=f.read_text()
  for k,v in [('ro.secure','1'),('service.adb.root','0')]:
   if re.search('^'+re.escape(k)+'=',s,re.M):s=re.sub('^'+re.escape(k)+'=.*$',k+'='+v,s,flags=re.M)
   else:s+=k+'='+v+'\n'
  if rel=='system/system/build.prop':
   s=re.sub(r'^ro.build.version.oneui=.*$','ro.build.version.oneui=80000',s,flags=re.M)
   s=re.sub(r'^ro.security.knoxmatrix=.*$','ro.security.knoxmatrix=false',s,flags=re.M)
  if rel=='system/product/etc/build.prop':s=re.sub(r'^remote_provisioning.tee.rkp_only=.*$','remote_provisioning.tee.rkp_only=false',s,flags=re.M)
  f.write_text(s)
f=D/'system/system/etc/floating_feature.xml';b=f.read_bytes();f.write_bytes(re.sub(rb'(<SEC_FLOATING_FEATURE_COMMON_SUPPORT_BIXBY>)(TRUE|FALSE)(</SEC_FLOATING_FEATURE_COMMON_SUPPORT_BIXBY>)',rb'\1FALSE\3',b))
script=R/'dryrun-modules.sh'
script.write_text('#!/bin/bash\nset -eu\nTARGET_CODENAME=star2lte\nPORTKIT_TRUST_PROFILE=true\nWORK_DIR=/home/mkla1111/s9-port-build/port-kit/inspect/phonefarm-consistency/build-dryrun-v2\n_EXYNOS9810_FINAL_SET_METADATA() { [ -e "$WORK_DIR/$2" ]; }\nDELETE_FROM_WORK_DIR() {\n case "$1/$2" in system/system/*) ;; *) return 1 ;; esac\n [ -f "$WORK_DIR/$1/$2" ] && rm "$WORK_DIR/$1/$2"\n return 0\n}\nLOG() { printf \'%s\\n\' "$*"; }\n'+f'\nMODPATH={C}/'+('z'*23+'_zz_genuine_kg_compat')+'\nsource "$MODPATH/customize.sh"\n'+f'MODPATH={C}/'+('z'*24+'_phonefarm_consistency')+'\nsource "$MODPATH/customize.sh"\n')
for mod in C.iterdir():subprocess.run(['bash','-n',str(mod/'customize.sh')],check=True)
subprocess.run(['bash',str(script)],check=True)
for c in m['changes']:
 p=c['path'];rel='system'+p if p.startswith(('/system/','/product/')) else p.lstrip('/')
 assert hashlib.sha256((D/rel).read_bytes()).hexdigest()==c['after'],p
for c in removed:assert not (D/c['build_path']).exists()
print('PAYLOAD_AND_MODULE_DRYRUN_PASS; metadata writer/full ROM packing not exercised')
