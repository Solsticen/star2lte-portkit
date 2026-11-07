from pathlib import Path
import hashlib,json,struct,zlib,zipfile
K=Path('/home/mkla1111/s9-port-build/port-kit');R=K/'workspace/custom-s947b-u14d-20261007';A=R/'runtime-fix';A.mkdir(exist_ok=True)
source=R/'tree/system/system/framework/framework.jar'
original='1a1178c9b2220c744be87870234f102738e4cc3fc993ef5ac0a74759b0fdbdc5'
assert hashlib.sha256(source.read_bytes()).hexdigest()==original
with zipfile.ZipFile(source) as z:b=bytearray(z.read('classes6.dex'))
def u32(o):return struct.unpack_from('<I',b,o)[0]
def uleb(o):
 v=s=0
 while True:
  x=b[o];o+=1;v|=(x&127)<<s
  if x<128:return v,o
  s+=7
ss,so=u32(0x38),u32(0x3c);ts,to=u32(0x40),u32(0x44);fs,fo=u32(0x50),u32(0x54);ms,mo=u32(0x58),u32(0x5c);cs,co=u32(0x60),u32(0x64)
strings=[]
for n in range(ss):
 o=u32(so+n*4);_,o=uleb(o);strings.append(bytes(b[o:b.index(0,o)]).decode('utf-8','replace'))
types=[strings[u32(to+n*4)] for n in range(ts)]
def ids(count,offset):
 out=[]
 for n in range(count):
  c,_,s=struct.unpack_from('<HHI',b,offset+n*8);out.append(types[c]+'->'+strings[s])
 return out
fields=ids(fs,fo);methods=ids(ms,mo)
klass='Lcom/samsung/android/rune/CoreRune;'
ranges=[]
for n in range(cs):
 if types[u32(co+n*32)]!=klass:continue
 off=u32(co+n*32+24);sf,off=uleb(off);inf,off=uleb(off);dm,off=uleb(off);vm,off=uleb(off)
 for i in range(sf+inf):_,off=uleb(off);_,off=uleb(off)
 for count in (dm,vm):
  mi=0
  for i in range(count):
   delta,off=uleb(off);mi+=delta;_,off=uleb(off);code,off=uleb(off)
   if code and methods[mi]==klass+'-><clinit>':ranges.append((code+16,code+16+u32(code+12)*2))
assert len(ranges)==1
field=fields.index(klass+'->FW_DYNAMIC_RESOLUTION_CONTROL');parse=methods.index('Ljava/lang/Integer;->parseInt')
oldidx=strings.index('2');newidx=strings.index('0');assert newidx<65536
pattern=struct.pack('<HHHHHHHH',0x056a,field,0x021a,oldidx,0x1071,parse,0x0002,0x030a)
start,end=ranges[0];block=bytes(b[start:end]);assert block.count(pattern)==1
pos=start+block.index(pattern)+6
before=hashlib.sha256(b).hexdigest();struct.pack_into('<H',b,pos,newidx)
b[12:32]=hashlib.sha1(b[32:]).digest();struct.pack_into('<I',b,8,zlib.adler32(b[12:])&0xffffffff)
assert b[12:32]==hashlib.sha1(b[32:]).digest() and u32(8)==zlib.adler32(b[12:])&0xffffffff
out=A/'framework-vrr-mode0.jar'
with zipfile.ZipFile(source) as src,zipfile.ZipFile(out,'w') as target:
 for info in src.infolist():target.writestr(info,bytes(b) if info.filename=='classes6.dex' else src.read(info.filename))
with zipfile.ZipFile(source) as src,zipfile.ZipFile(out) as target:
 assert target.testzip() is None and src.namelist()==target.namelist()
 for name in src.namelist():
  if name!='classes6.dex':assert src.read(name)==target.read(name)
record={'source_sha256':original,'target_sha256':hashlib.sha256(out.read_bytes()).hexdigest(),'method':klass+'-><clinit>','dex':'classes6.dex','operand_offset':pos,'old_hfr_mode':'2','new_hfr_mode':'0','why':'S9+ fixed60Hz matches floating_feature HFR_MODE0; disable donor VRR capability and dependent history/token paths through existing initialization','dex_before':before,'dex_after':hashlib.sha256(b).hexdigest(),'other_jar_entries_identical':True,'zip_crc':'PASS','runtime':'NOT_RUN'}
(A/'vrr-mode0-patch.json').write_text(json.dumps(record,indent=2));print(json.dumps(record,indent=2))
