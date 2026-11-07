from pathlib import Path
import struct,subprocess,hashlib,json,sys
K=Path('/home/mkla1111/s9-port-build/port-kit')
P=K/'workspace/custom-s947b-u14d-vrr0-20261007/tree/system/system/lib64/libbluetooth_jni.so'
if len(sys.argv)>1:P=Path(sys.argv[1])
b=P.read_bytes(); print('SOURCE_SHA256',hashlib.sha256(b).hexdigest())
assert b[:6]==b'\x7fELF\x02\x01' and struct.unpack_from('<H',b,18)[0]==183
phoff=struct.unpack_from('<Q',b,32)[0];psz,pnum=struct.unpack_from('<HH',b,54)
segments=[struct.unpack_from('<IIQQQQQQ',b,phoff+i*psz) for i in range(pnum)]
def va(off):
 for kind,flags,fo,addr,_,size,_,_ in segments:
  if kind==1 and fo<=off<fo+size:return addr+off-fo
 raise ValueError(off)
refs={}
needles=[sys.argv[2].encode()] if len(sys.argv)>2 else [b'DBFW+ SCO packet type enable',b'vkSupport checker:',b'vkSupport =']
for needle in needles:
 pos=b.find(needle); assert pos>=0
 # Strings can be embedded in longer log format strings; find true beginning.
 start=b.rfind(b'\0',0,pos)+1;addr=va(start); page=addr&~0xfff
 print('STRING',needle.decode(),'ADDR',hex(addr),'TEXT',b[start:b.find(b'\0',start)].decode())
 hits=[]
 for kind,flags,fo,base,_,size,_,_ in segments:
  if kind!=1 or not flags&1:continue
  for off in range(fo,fo+size-4,4):
   ins=struct.unpack_from('<I',b,off)[0]
   if ins&0x9f000000!=0x90000000:continue
   imm=((ins>>5)&0x7ffff)<<2 | ((ins>>29)&3)
   if imm&(1<<20):imm-=1<<21
   pc=base+off-fo
   if (pc&~0xfff)+(imm<<12)!=page:continue
   reg=ins&31
   for nxt in range(off+4,min(off+100,fo+size-4),4):
    ins2=struct.unpack_from('<I',b,nxt)[0]
    if ins2&0xff000000==0x91000000 and (ins2>>5)&31==reg:
     add=((ins2>>10)&0xfff)<<(12 if ins2&(1<<22) else 0)
     if page+add==addr:hits.append(base+nxt-fo)
 print('REFERENCES',*[hex(a) for a in hits])
 refs[needle.decode()]=hits
 for a in hits[:5]:
  r=subprocess.run(['llvm-objdump','-d',f'--start-address={a-128}',f'--stop-address={a+400}',str(P)],capture_output=True,text=True,check=True)
  print(r.stdout)
(K/'inspect/bluetooth-restore-20261008/native-string-refs.json').write_text(json.dumps(refs,indent=2))
