from pathlib import Path
import sys,struct
P=Path('/home/mkla1111/s9-port-build/port-kit/workspace/custom-s947b-u14d-vrr0-20261007/tree/system/system/lib64/libbluetooth_jni.so')
b=P.read_bytes();ph=struct.unpack_from('<Q',b,32)[0];sz,n=struct.unpack_from('<HH',b,54)
for arg in sys.argv[1:]:
 a=int(arg,0)
 for i in range(n):
  k,f,o,v,_,s,_,_=struct.unpack_from('<IIQQQQQQ',b,ph+i*sz)
  if k==1 and v<=a<v+s:
   off=o+a-v;end=b.find(b'\0',off,off+300)
   print(hex(a),repr(b[off:end].decode(errors='replace')));break
