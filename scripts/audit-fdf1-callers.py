from pathlib import Path
import struct,subprocess
K=Path('/home/mkla1111/s9-port-build/port-kit')
P=K/'workspace/custom-s947b-u14d-vrr0-20261007/tree/system/system/lib64/libbluetooth_jni.so'
b=P.read_bytes();ph=struct.unpack_from('<Q',b,32)[0];sz,n=struct.unpack_from('<HH',b,54)
hits=[]
for i in range(n):
 kind,flags,off,va,_,size,_,_=struct.unpack_from('<IIQQQQQQ',b,ph+i*sz)
 if kind!=1 or not flags&1:continue
 for p in range(off,off+size-4,4):
  ins=struct.unpack_from('<I',b,p)[0]
  if ins&0xffffffe0==0x529fbe20:hits.append(va+p-off)
print('FDF1_IMMEDIATES',*[hex(a) for a in hits])
for a in hits:
 print(subprocess.check_output(['llvm-objdump','-d',f'--start-address={a-56}',f'--stop-address={a+52}',str(P)],text=True))
