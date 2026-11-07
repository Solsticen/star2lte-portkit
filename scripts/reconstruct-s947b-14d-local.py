"""Recreate the exact VPS-signed universal ZIP from audited OS block maps."""
from pathlib import Path
import array, gzip, hashlib, json, mmap, shutil, sys, zipfile
import brotli

root=Path(__file__).resolve().parents[2]
out=root/'outputs/custom-s947b-u14d-20261007'
transport=out/'transport';base=root/'outputs/universal-fn-20261007/images'
recipe=json.loads((transport/'zip-recipe.json').read_text())
manifest=json.loads((transport/'build-manifest.json').read_text())
assert brotli.__version__=='1.2.0' and sys.byteorder=='little'
assert shutil.disk_usage(out).free>24*1024**3, 'Insufficient local workspace space'

def sha(path):
    h=hashlib.sha256()
    with path.open('rb') as f:
        while b:=f.read(8*1024*1024):h.update(b)
    return h.hexdigest()

raw=out/'images';raw.mkdir(exist_ok=True)
payload=out/'payload';payload.mkdir(exist_ok=True)
for part in ('system','vendor','odm'):
    record=json.loads((transport/(part+'.json')).read_text())
    assert sha(base/(part+'.img'))==record['base_sha256']
    assert sha(transport/(part+'.map.gz'))==record['map_sha256']
    assert sha(transport/(part+'.novel.gz'))==record['novel_sha256']
    path=raw/(part+'.img')
    if not path.exists() or path.stat().st_size!=record['size'] or sha(path)!=record['target_sha256']:
        indices=array.array('i',gzip.decompress((transport/(part+'.map.gz')).read_bytes()))
        assert len(indices)==record['total_blocks'] and len(indices)*4096==record['size']
        novel_count=0;h=hashlib.sha256()
        with (base/(part+'.img')).open('rb') as b,path.open('wb') as target,gzip.open(transport/(part+'.novel.gz'),'rb') as novel:
            with mmap.mmap(b.fileno(),0,access=mmap.ACCESS_READ) as mapped:
                for index in indices:
                    if index==-1:data=novel.read(4096);novel_count+=1
                    else:
                        assert 0<=index<record['base_size']//4096
                        data=mapped[index*4096:(index+1)*4096]
                    assert len(data)==4096;target.write(data);h.update(data)
            assert not novel.read(1)
        assert novel_count==record['novel_blocks'] and h.hexdigest()==record['target_sha256']
    print('LOCAL_CLEAN_IMAGE_MATCH',part,flush=True)
    compressed=payload/(part+'.new.dat.br')
    original=root/'outputs/universal-fn-20261007/payload'/(part+'.new.dat.br')
    if part in ('vendor','odm') and original.is_file() and sha(original)==manifest['payloads'][part]['compressed_sha256']:
        shutil.copy2(original,compressed)
    if not compressed.exists() or sha(compressed)!=manifest['payloads'][part]['compressed_sha256']:
        encoder=brotli.Compressor(mode=brotli.MODE_GENERIC,quality=4,lgwin=22)
        with path.open('rb') as src,compressed.open('wb') as target:
            while b:=src.read(65536):target.write(encoder.process(b))
            target.write(encoder.finish())
        assert sha(compressed)==manifest['payloads'][part]['compressed_sha256']
    print('LOCAL_COMPRESSED_PAYLOAD_MATCH',part,flush=True)

for model,entry in manifest['boots'].items():
    path=payload/('boot-'+model+'.img')
    source=(out/'diagnostic-payload-F/new-boot.img') if model=='SM-G965F' else out/'boot-N-custom-U14D.img'
    shutil.copy2(source,path)
    assert path.stat().st_size==entry['size'] and sha(path)==entry['sha256']
assert sha(transport/'zip-framing.gz')==recipe['framing_sha256']
segments=[{**row,'kind':'frame'} for row in recipe['frames']]+[{**row,'kind':'payload'} for row in recipe['payloads']]
final=out/recipe['release']['zip'];partial=final.with_suffix('.zip.partial')
with gzip.open(transport/'zip-framing.gz','rb') as framing,partial.open('wb') as target:
    cursor=0
    for segment in sorted(segments,key=lambda x:x['offset']):
        assert cursor==segment['offset']
        stream=framing if segment['kind']=='frame' else (payload/segment['name']).open('rb')
        try:
            remaining=segment['size']
            while remaining:
                data=stream.read(min(8*1024*1024,remaining));assert data
                target.write(data);remaining-=len(data)
        finally:
            if segment['kind']=='payload':stream.close()
        cursor+=segment['size']
    assert not framing.read(1)
assert partial.stat().st_size==recipe['release']['size']
assert sha(partial)==recipe['release']['sha256']
with zipfile.ZipFile(partial) as z:assert z.testzip() is None
partial.replace(final)
(out/'release.json').write_text(json.dumps(recipe['release'],indent=2))
print('EXACT_VPS_SIGNED_UNIVERSAL_ZIP_MIRROR_PASS',str(final),flush=True)

