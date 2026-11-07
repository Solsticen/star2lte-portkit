"""Print every pinned native caller of the old private read/write ABI."""
from pathlib import Path
import hashlib, json, re, struct, subprocess
k=Path('/home/mkla1111/s9-port-build/port-kit')
o=k/'inspect/bluetooth-restore-20261008'
p=o/'libbluetooth_jni-legacy-controller-v5.so';b=p.read_bytes()
assert hashlib.sha256(b).hexdigest()=='03d60ed52c8f52671309903962427ef2311119b462d9660661008cfa02ff7d89'
disasm=lambda *options:subprocess.check_output(['llvm-objdump','-d',*options,str(p)],text=True)
plt=disasm('--section=.plt')
targets={name:int(addr,16) for addr,name in re.findall(r'^([0-9a-f]+) <(_ZN18VaultKeeperManager(?:4readEiPcPi|5writeEiPci))@plt>:',plt,re.M)}
assert len(targets)==2,targets
phoff=struct.unpack_from('<Q',b,32)[0];stride,count=struct.unpack_from('<HH',b,54)
results=[]
for n in range(count):
    kind,flags,off,va,_,length,_,_=struct.unpack_from('<IIQQQQQQ',b,phoff+n*stride)
    if kind!=1 or not flags&1:continue
    for i in range(off,off+length-4,4):
        word=struct.unpack_from('<I',b,i)[0]
        if word&0xfc000000!=0x94000000:continue
        imm=word&0x3ffffff
        if imm&(1<<25):imm-=1<<26
        pc=va+i-off;target=pc+imm*4
        for name,address in targets.items():
            if target==address:
                text=disasm('--start-address='+hex(pc-160),'--stop-address='+hex(pc+100))
                results.append(dict(symbol=name,caller=hex(pc),disassembly=text))
                print('CALLER',name,hex(pc));print(text)
(o/'key-store-v6/caller-abi.json').write_text(json.dumps(results,indent=2))
print('CALLER_COUNT',len(results))
