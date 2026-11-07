"""Bounded, F-only OS trial payload; no phone keys or user state are inputs."""
from pathlib import Path
import gzip, hashlib, json, shutil, struct
k=Path('/home/mkla1111/s9-port-build/port-kit')
o=k/'inspect/bluetooth-restore-20261008/key-store-v6'
p=o/'trial';p.mkdir(exist_ok=True)
lock=json.loads((o/'build-lock.json').read_text())
original=(o.parent/'libbluetooth_jni-legacy-controller-v5.so').read_bytes()
sha=lambda data:hashlib.sha256(data).hexdigest()
assert sha(original)==lock['native_before_sha256']
# Audit established these are the only three private read/write call sites.
# read allocates32 and initializes output length0; all accesses select slot2.
pins={0x68fa2c:0x52800400,0x68fa34:0xb90013ff,0x68fa50:0x52800041,
      0x68fa60:0x941950c4,0x68fc58:0x52800041,0x68fc64:0x94195043,
      0x690198:0x52800400,0x6901c4:0x52800041,0x6901cc:0x52800403,
      0x6901d0:0x94194ef0}
phoff=struct.unpack_from('<Q',original,32)[0];stride,count=struct.unpack_from('<HH',original,54)
def offset(address):
    hits=[]
    for n in range(count):
        kind,flags,off,va,_,length,_,_=struct.unpack_from('<IIQQQQQQ',original,phoff+n*stride)
        if kind==1 and flags&1 and va<=address<va+length:hits.append(off+address-va)
    assert len(hits)==1
    return hits[0]
for address,value in pins.items():assert struct.unpack_from('<I',original,offset(address))[0]==value
callers=json.loads((o/'caller-abi.json').read_text())
assert {r['caller'] for r in callers}=={'0x68fa60','0x68fc64','0x6901d0'}
lock['native_read_buffer_contract_audit']='PASS_PINNED_SLOT2_MALLOC32_OUTPUT_LENGTH0'
(o/'build-lock.json').write_text(json.dumps(lock,indent=2))
library=(o/'libportkit_btstore.so').read_bytes()
native=(o/'libbluetooth_jni-android-keystore-v6.so').read_bytes()
assert sha(library)==lock['adapter_sha256'] and sha(native)==lock['native_after_sha256']
(p/'libportkit_btstore.so').write_bytes(library)
compressed=gzip.compress(native,compresslevel=6,mtime=0)
chunks=[]
for index,start in enumerate(range(0,len(compressed),1024*1024)):
    name=f'native.gz.{index:02d}';data=compressed[start:start+1024*1024]
    (p/name).write_bytes(data);chunks.append(dict(name=name,size=len(data),sha256=sha(data)))
lock.update(payload_chunks=chunks,native_gzip_sha256=sha(compressed),native_size=len(native),adapter_size=len(library))
(p/'trial-lock.json').write_text(json.dumps(lock,indent=2))
print(json.dumps({key:lock[key] for key in ('native_after_sha256','adapter_sha256','native_read_buffer_contract_audit','native_size','adapter_size','payload_chunks')},indent=2))
