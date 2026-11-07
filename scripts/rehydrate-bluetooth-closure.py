from pathlib import Path
import subprocess,hashlib,json,re,shutil
k=Path('/home/mkla1111/s9-port-build/port-kit')
inputfile=k/'inspect/bluetooth-target-closure-hashes.txt'
assert inputfile.exists(),'capture required'
t=inputfile.read_text()
listing=t.split('BEGIN_BT_LINKER_LIST\n')[1].split('END_BT_LINKER_LIST')[0]
hashtext=t.split('BEGIN_BT_CLOSURE_HASHES\n')[1].split('END_BT_CLOSURE_HASHES')[0]
hashes=dict((n,h) for h,n in re.findall(r'^([0-9a-f]{64})\s+([^\s]+)$',hashtext,re.M))
root=k/'inspect/bluetooth-vk1-hash-rehydrated';root.mkdir(exist_ok=True)
paths=re.findall(r'=> (/(?:system|vendor|apex)/\S+)',listing)
paths=['/system/lib64/libbluetooth_jni.so','/system/bin/bootstrap/linker64']+paths
paths=list(dict.fromkeys(paths))
source_roots=[k/'workspace/un1ca/out/target/star2lte/work_dir', k/'inspect/vaultkeeper1-candidate',k/'inspect/art-bluetooth-linker-probe',k/'inspect/statsd-bluetooth-linker-probe',k/'inspect/i18n-bluetooth-linker-probe/libs']
files=[];missing={}
def find_source(path,h):
 p=Path(path);name=p.name
 options=[]
 if name=='libbluetooth_jni.so':options.append(k/'inspect/libbluetooth_jni-vaultkeeper1.so')
 if path.startswith('/system/'):
  options.append(source_roots[0]/'system'/path[1:])
 if path.startswith('/vendor/'):options.append(source_roots[0]/path[1:])
 options.append(source_roots[1]/path[1:])
 for source in source_roots[2:]:options += list(source.rglob(name))
 for p in dict.fromkeys(options):
  if p.is_file() and hashlib.sha256(p.read_bytes()).hexdigest()==h:return p
 return None
for path in paths:
 flat=path.replace('/','_');h=hashes.get(flat);assert h,(path,'no target hash')
 src=find_source(path,h)
 if src is None:missing[path]=h;continue
 dest=root/flat;shutil.copyfile(src,dest);files.append({'target_path':path,'sha256':h,'local_source':str(src)})
(r:=root/'_system_lib64_libbluetooth_jni.so.list').write_text(listing)
assert hashlib.sha256(r.read_bytes()).hexdigest()==hashes[r.name],'listing mismatch'
report={'status':'MISSING_SOURCES' if missing else 'ALL_TARGET_HASHES_MATCH','actual_device_hashes':str(inputfile),'closure_files':files,'missing_sources':missing,'executed_android_entrypoints':False}
(k/'inspect/bluetooth-vk1-rehydration.json').write_text(json.dumps(report,indent=2)+'\n')
print('REHYDRATED_FILES',len(files),'MISSING',json.dumps(missing))
assert not missing
