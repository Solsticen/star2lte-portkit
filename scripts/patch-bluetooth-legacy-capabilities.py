"""S9 legacy-controller compatibility: truthful DBFW+ OFF and omit optional LE debug."""
from pathlib import Path
import struct,hashlib,json,subprocess
K=Path('/home/mkla1111/s9-port-build/port-kit');O=K/'inspect/bluetooth-restore-20261008'
P=O/'libbluetooth_jni-dbfwplus-unsupported.so';b=P.read_bytes()
assert hashlib.sha256(b).hexdigest()=='7c25534e6be4e358998707fcc49b871a8fd59a614165107ff3e037684b0038d3'
ph=struct.unpack_from('<Q',b,32)[0];sz,n=struct.unpack_from('<HH',b,54)
def offset(a):
 hits=[]
 for i in range(n):
  k,f,o,v,_,s,_,_=struct.unpack_from('<IIQQQQQQ',b,ph+i*sz)
  if k==1 and f&1 and v<=a<v+s:hits.append(o+a-v)
 assert len(hits)==1
 return hits[0]
edits=[(0x610cdc,0x39402e68,0x39002e7f,'Clear parsed DBFW+ field before consumers'),
       (0x610cf0,0x39006288,0x3900629f,'Clear cached DBFW+ capability for ACL consumers'),
       (0x611108,0x52813108,0x14000017,'Skip optional LE connection-failure debug log/command to normal cleanup')]
out=bytearray(b);r=[]
assert struct.unpack_from('<I',b,offset(0x611144))[0]==0x52803408 # subopcode 0xa0, enable=1
assert struct.unpack_from('<I',b,offset(0x611164))[0]==0xaa1303e0 # existing cleanup entry
for a,old,new,meaning in edits:
 off=offset(a);assert struct.unpack_from('<I',b,off)[0]==old
 struct.pack_into('<I',out,off,new);r.append({'address':hex(a),'file_offset':off,'old':old,'new':new,'effect':meaning})
assert len(out)==len(b)
changed=[i for i,(x,y) in enumerate(zip(b,out)) if x!=y]
assert all(any(offset(a)<=i<offset(a)+4 for a,_,_,_ in edits) for i in changed)
T=O/'libbluetooth_jni-legacy-controller-v5.so';T.write_bytes(out)
report={'source_sha256':hashlib.sha256(b).hexdigest(),'target_sha256':hashlib.sha256(out).hexdigest(),'edits':r,'changed_bytes_since_v4':len(changed),'debug_command':'0xFDF1 / 0xA0 / 1','hci_timeout_enforcement_unchanged':True,'standard_bluetooth_unchanged':True,'vaultkeeper_and_crypto_unchanged':True,'status':'NOT_RUN'}
(O/'legacy-controller-v5-lock.json').write_text(json.dumps(report,indent=2));print(json.dumps(report,indent=2))
subprocess.run(['llvm-objdump','-d','--start-address=0x610cdc','--stop-address=0x610d04',str(T)],check=True)
subprocess.run(['llvm-objdump','-d','--start-address=0x611108','--stop-address=0x61116c',str(T)],check=True)
