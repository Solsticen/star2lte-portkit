"""Pinned S9 compatibility gate for Samsung DBFW+ SCO. HCI failure checks stay intact."""
from pathlib import Path
import struct,hashlib,json,subprocess,sys
K=Path('/home/mkla1111/s9-port-build/port-kit')
P=K/'workspace/custom-s947b-u14d-vrr0-20261007/tree/system/system/lib64/libbluetooth_jni.so'
O=K/'inspect/bluetooth-restore-20261008'
active=len(sys.argv)>1 and sys.argv[1]=='active-apex'
if active:P=O/'libbluetooth_jni-active-apex.so'
b=P.read_bytes()
expected='fe25f2682da9ea9933d5b3252e9323496255965f3e96471a025814db0c855d93' if active else '97853261552fa6f637cccdfff979492d41bfa94bf9d296c79c772390011d6b01'
assert hashlib.sha256(b).hexdigest()==expected
assert b[:6]==b'\x7fELF\x02\x01' and struct.unpack_from('<H',b,18)[0]==183
phoff=struct.unpack_from('<Q',b,32)[0];stride,count=struct.unpack_from('<HH',b,54)
def offset(addr):
 hits=[]
 for i in range(count):
  kind,flags,off,va,_,size,_,_=struct.unpack_from('<IIQQQQQQ',b,phoff+i*stride)
  if kind==1 and flags&1 and va<=addr<va+size:hits.append(off+addr-va)
 assert len(hits)==1
 return hits[0]
# Disassembly ties this field to the DBFW+ SCO 0xFDF1/0x32/0x01 branch.
# Set the private vendor capability false, then take the existing inactive
# path which clears the associated active flag. Standard HFP stays enabled.
edits=[(0x62c564,0x394cc281,0x2a1f03e1), # ldrb w1,[x20,#0x330] -> mov w1,wzr
       (0x62c568,0x7100043f,0x390cc281), # cmp w1,#1 -> strb w1,[x20,#0x330]
       (0x62c56c,0x540002c1,0x14000039)] # b.ne 62c5c4 -> b 62c650
# Adjacent original command emission and inactive branch are mandatory pins.
assert struct.unpack_from('<I',b,offset(0x62c5b0))[0]==0x529fbe20
assert struct.unpack_from('<I',b,offset(0x62c658))[0]==0x390cd11f
out=bytearray(b);records=[]
for va,old,new in edits:
 off=offset(va);assert struct.unpack_from('<I',b,off)[0]==old
 struct.pack_into('<I',out,off,new)
 records.append({'virtual_address':hex(va),'file_offset':off,'old':hex(old),'new':hex(new)})
changed=[i for i,(a,c) in enumerate(zip(b,out)) if a!=c]
assert len(out)==len(b) and all(any(offset(va)<=i<offset(va)+4 for va,_,_ in edits) for i in changed)
T=O/('libbluetooth_jni-active-apex-dbfwplus-unsupported.so' if active else 'libbluetooth_jni-dbfwplus-unsupported.so');T.write_bytes(out)
report={'source_sha256':hashlib.sha256(b).hexdigest(),'after_sha256':hashlib.sha256(out).hexdigest(),'edits':records,'changed_bytes':len(changed),'scope':'S9 BCM4361 profile; unsupported DBFW+ SCO private capability and active flag false','hci_timeout_checks_unchanged':True,'standard_hfp_unchanged':True,'vaultkeeper_and_crypto_unchanged':True,'runtime_status':'NOT_RUN'}
(O/('dbfwplus-active-apex-patch-lock.json' if active else 'dbfwplus-patch-lock.json')).write_text(json.dumps(report,indent=2))
print(json.dumps(report,indent=2))
subprocess.run(['llvm-objdump','-d','--start-address=0x62c560','--stop-address=0x62c684',str(T)],check=True)
