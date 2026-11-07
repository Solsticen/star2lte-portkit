from pathlib import Path
import hashlib,struct,subprocess,shutil,json
k=Path('/home/mkla1111/s9-port-build/port-kit')
s=k/'workspace/un1ca/out/target/star2lte/work_dir/system/system/lib64/libbluetooth_jni.so'
o=k/'inspect/libbluetooth_jni-vaultkeeper1.so'
assert hashlib.sha256(s.read_bytes()).hexdigest()=='97853261552fa6f637cccdfff979492d41bfa94bf9d296c79c772390011d6b01'
assert not o.exists()
def code_sections(p):
 b=p.read_bytes();off=struct.unpack_from('<Q',b,40)[0];stride,count,namesidx=struct.unpack_from('<HHH',b,58)
 def sec(i):return struct.unpack_from('<IIQQQQIIQQ',b,off+stride*i)
 n=sec(namesidx);names=b[n[4]:n[4]+n[5]];out={}
 for i in range(count):
  r=sec(i)
  if r[2]&4:out[names[r[0]:].split(b'\0',1)[0].decode()]=hashlib.sha256(b[r[4]:r[4]+r[5]]).hexdigest()
 return out
shutil.copyfile(s,o)
subprocess.run(['patchelf','--replace-needed','libvkmanager.so','libvkmanager_s9.so',str(o)],check=True)
subprocess.run(['patchelf','--set-rpath','/system/lib64/hw/vaultkeeper1',str(o)],check=True)
assert code_sections(s)==code_sections(o)
needed=lambda p:subprocess.check_output(['patchelf','--print-needed',str(p)],text=True).splitlines()
assert needed(o)==['libvkmanager_s9.so' if n=='libvkmanager.so' else n for n in needed(s)]
req={'_ZN18VaultKeeperManager11getInstanceEv','_ZN18VaultKeeperManager4readEiPcPi','_ZN18VaultKeeperManager12freeInstanceEv','_ZN18VaultKeeperManager5writeEiPci'}
man=k/'inspect/vaultkeeper1-candidate/system/lib64/hw/vaultkeeper1/libvkmanager_s9.so'
syms=subprocess.check_output(['readelf','--dyn-syms','-W',str(man)],text=True)
assert all(x in syms for x in req)
r={'source_sha256':hashlib.sha256(s.read_bytes()).hexdigest(),'sha256':hashlib.sha256(o.read_bytes()).hexdigest(),'code_sections_unchanged':True,'needed':needed(o),'manager_symbols':sorted(req),'status':'OFFLINE_METADATA_CANDIDATE_NOT_RUNTIME_VERIFIED'}
(k/'inspect/bluetooth-vaultkeeper1-candidate.json').write_text(json.dumps(r,indent=2)+'\n')
print(json.dumps(r))
