from pathlib import Path
import hashlib,json,re
K=Path('/home/mkla1111/s9-port-build/port-kit');W=K/'workspace/un1ca/out/target/star2lte/work_dir';R=K/'inspect/phonefarm-consistency'
m=json.loads((R/'manifest-buildcheck.json').read_text());out={}
for c in m['changes']:
 p=c['path'];rel='system'+p if p.startswith(('/system/','/product/')) else p.lstrip('/');f=W/rel
 before=hashlib.sha256(f.read_bytes()).hexdigest() if f.is_file() else None
 vals=[before]
 if f.is_file() and p.endswith('build.prop'):
  s=f.read_text()
  for key,value in [('ro.secure','1'),('service.adb.root','0')]:
   if re.search('^'+re.escape(key)+'=',s,re.M):s=re.sub('^'+re.escape(key)+'=.*$',key+'='+value,s,flags=re.M)
   else:s+=key+'='+value+'\n'
  if p=='/system/build.prop':
   s=re.sub(r'^ro.build.version.oneui=.*$','ro.build.version.oneui=80000',s,flags=re.M)
   s=re.sub(r'^ro.security.knoxmatrix=.*$','ro.security.knoxmatrix=false',s,flags=re.M)
  if p.startswith('/product/'):
   s=re.sub(r'^remote_provisioning.tee.rkp_only=.*$','remote_provisioning.tee.rkp_only=false',s,flags=re.M)
  vals.append(hashlib.sha256(s.encode()).hexdigest())
 if p=='/system/etc/floating_feature.xml':
  s=f.read_bytes();s=re.sub(rb'(<SEC_FLOATING_FEATURE_COMMON_SUPPORT_BIXBY>)(TRUE|FALSE)(</SEC_FLOATING_FEATURE_COMMON_SUPPORT_BIXBY>)',rb'\1FALSE\3',s)
  vals.append(hashlib.sha256(s).hexdigest())
 out[p]=vals
(R/'build-allowed-baselines.json').write_text(json.dumps(out,indent=2));print('BUILD_KNOWN_BASELINES_WRITTEN')
