"""Export 4 KiB OS-block reuse maps and exact signed ZIP framing.

Transfers only changed public OS content. No device/user-state partitions.
"""
from pathlib import Path
import array, gzip, hashlib, json, mmap, struct, sys, zipfile
K=Path('/home/mkla1111/s9-port-build/port-kit');R=K/'workspace/custom-s947b-u14d-vrr0-20261007'
B=K/'workspace/custom-s947b-u14d-20261007/images';T=R/'transport';T.mkdir(exist_ok=True)
manifest=json.loads((R/'build-manifest.json').read_text());block_size=4096
if '--framing-only' not in sys.argv:
    for part in ('system','vendor','odm'):
        base=B/(part+'.img');target=R/'images'/(part+'.img')
        before=hashlib.sha256();after=hashlib.sha256();index={}
        with base.open('rb') as f:
            for number in range(base.stat().st_size//block_size):
                data=f.read(block_size);before.update(data)
                key=hashlib.blake2b(data,digest_size=16).digest()
                if key not in index:index[key]=number
        print('BASE_BLOCK_INDEX_READY',part,len(index),flush=True)
        reuse=array.array('i');novel_count=0
        with base.open('rb') as source,target.open('rb') as f,gzip.open(T/(part+'.novel.gz'),'wb',compresslevel=1) as novel:
            with mmap.mmap(source.fileno(),0,access=mmap.ACCESS_READ) as mapped:
                while data:=f.read(block_size):
                    assert len(data)==block_size;after.update(data)
                    position=index.get(hashlib.blake2b(data,digest_size=16).digest())
                    if position is not None and mapped[position*block_size:(position+1)*block_size]==data:
                        reuse.append(position)
                    else:reuse.append(-1);novel.write(data);novel_count+=1
        assert after.hexdigest()==manifest['payloads'][part]['sha256']
        assert sys.byteorder=='little'
        with gzip.open(T/(part+'.map.gz'),'wb',compresslevel=1) as f:f.write(reuse.tobytes())
        record={'block_size':block_size,'size':target.stat().st_size,'base_size':base.stat().st_size,
                'base_sha256':before.hexdigest(),'target_sha256':after.hexdigest(),
                'map_sha256':hashlib.sha256((T/(part+'.map.gz')).read_bytes()).hexdigest(),
                'novel_sha256':hashlib.sha256((T/(part+'.novel.gz')).read_bytes()).hexdigest(),
                'novel_blocks':novel_count,'total_blocks':len(reuse)}
        (T/(part+'.json')).write_text(json.dumps(record,indent=2))
        print('REUSE_MAP_READY',part,novel_count,(T/(part+'.novel.gz')).stat().st_size,flush=True)
        del index,reuse
if '--raw-only' in sys.argv:raise SystemExit(0)
signed=R/'out/PortKit_Custom_S947B_G965FN_U14D_VRR0_Android16-sign.zip'
receipt=json.loads((R/'out/release.json').read_text());payloads=[]
with zipfile.ZipFile(signed) as z,signed.open('rb') as src:
    for name in ('boot-SM-G965F.img','boot-SM-G965N.img','system.new.dat.br','vendor.new.dat.br','odm.new.dat.br'):
        item=z.getinfo(name);assert item.compress_type==zipfile.ZIP_STORED
        src.seek(item.header_offset);head=src.read(30);assert head[:4]==b'PK\x03\x04'
        name_len,extra_len=struct.unpack_from('<HH',head,26)
        offset=item.header_offset+30+name_len+extra_len
        key=manifest['boots'][name[5:-4]]['sha256'] if name.startswith('boot-') else manifest['payloads'][name.split('.')[0]]['compressed_sha256']
        payloads.append({'name':name,'offset':offset,'size':item.file_size,'sha256':key})
    frames=[];cursor=0
    with gzip.open(T/'zip-framing.gz','wb',compresslevel=1) as out:
        for item in sorted(payloads,key=lambda x:x['offset'])+[{'offset':signed.stat().st_size,'size':0}]:
            length=item['offset']-cursor;assert length>=0
            if length:
                src.seek(cursor);remaining=length
                while remaining:
                    b=src.read(min(1024*1024,remaining));assert b;out.write(b);remaining-=len(b)
                frames.append({'offset':cursor,'size':length})
            cursor=item['offset']+item['size']
recipe={'release':receipt,'payloads':payloads,'frames':frames,
        'framing_sha256':hashlib.sha256((T/'zip-framing.gz').read_bytes()).hexdigest()}
(T/'zip-recipe.json').write_text(json.dumps(recipe,indent=2))
(T/'build-manifest.json').write_text(json.dumps(manifest,indent=2))
print('EXACT_UNIVERSAL_ZIP_FRAMING_READY',flush=True)
