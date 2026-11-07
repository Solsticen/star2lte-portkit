"""Rehydrate actual ARM32 probe closure by hashes and audit strong symbols."""
from pathlib import Path
import re, hashlib, shutil, json
k=Path('/home/mkla1111/s9-port-build/port-kit')
w=k/'workspace/un1ca/out/target/star2lte/work_dir'
capture=k/'inspect/omx-egl-loader-closure.txt';text=capture.read_text()
assert 'OMX_EGL_LOADER_LIST_PASS_NO_ANDROID_ENTRYPOINTS_EXECUTED' in text
root=k/'inspect/omx-egl-rehydrated';root.mkdir(exist_ok=True)
options=[k/'inspect/omx-native32-egl/payload',k/'inspect/camera-native32-ui/payload',k/'inspect/camera-native32-ui/vndk-lib/lib',k/'workspace/un1ca/unica/patches/exynos9810_device_stack/embedded/exynos9810_legacy_port/device_port/patches/general_fixes/system/lib']
hashes=dict((p,h) for h,p in re.findall(r'^([a-f0-9]{64})\s+(/\S+)$',text,re.M))
rehydrated={};missing={}
for path,h in hashes.items():
    p=Path(path)
    candidates=[w/'system'/path[1:] if path.startswith('/system/') else w/path[1:]]
    candidates += [b/p.name for b in options]
    candidates += [options[-1]/'bootstrap'/p.name]
    if path=='/system/bin/bootstrap/linker':
        candidates += [options[-1].parent/'bin/bootstrap/linker']
    src=next((q for q in candidates if q.is_file() and hashlib.sha256(q.read_bytes()).hexdigest()==h),None)
    if src is None:missing[path]=h;continue
    dst=root/path.replace('/','_');shutil.copyfile(src,dst)
    rehydrated[path]={'sha256':h,'source':str(src)}
assert not missing,json.dumps(missing)
# Reuse the reviewed symbol/version parser without executing its Bluetooth audit.
ns={}
parser=(k/'scripts/audit-bluetooth-rehydrated-symbols.py').read_text().split('results = {}',1)[0]
exec(compile(parser,'shared-symbol-parser','exec'),ns)
symbols=ns['symbols'];versions=ns['global_definitions_and_versions']
results={}
for entry,listing in re.findall(r'BEGIN_LIST (/\S+)\n(.*?)END_LIST\n',text,re.S):
    paths=list(dict.fromkeys([entry,'/system/bin/bootstrap/linker']+re.findall(r'=> (/(?:vendor|system|apex)/\S+)',listing)))
    assert all(p in rehydrated for p in paths)
    files=[root/p.replace('/','_') for p in paths]
    parsed={p:symbols(p) for p in files};provided=set().union(*(v[0] for v in parsed.values()))
    meta={p:versions(p) for p in files};unresolved={};fallbacks=[]
    for p,(_,requests) in parsed.items():
        bad=[]
        for name,version in sorted(requests-provided,key=lambda v:(v[0],v[1] or '')):
            global_providers=[q.name for q,(defs,vers) in meta.items() if version is not None and name in defs and version not in vers]
            if global_providers:fallbacks.append({'consumer':p.name,'symbol':name,'version':version,'global_providers':global_providers})
            else:bad.append(name+('@'+version if version else ''))
        if bad:unresolved[p.name]=bad
    results[entry]={'file_count':len(files),'unresolved':unresolved,'global_version_fallbacks':fallbacks,'paths':paths}
r={'status':'FAIL' if any(v['unresolved'] for v in results.values()) else 'PASS_STATIC_CLOSURE_NOT_RUNTIME','device_capture_sha256':hashlib.sha256(capture.read_bytes()).hexdigest(),'actual_target_hashes_matched':rehydrated,'closures':results,'limitations':['No constructors, HAL or TA entrypoints run','Provider ordering and ABI semantics require normal Android validation']}
(k/'inspect/omx-egl-symbol-audit.json').write_text(json.dumps(r,indent=2)+'\n')
print(r['status'],'FILES',len(rehydrated))
for entry,v in results.items():print(entry,'UNRESOLVED',json.dumps(v['unresolved']))
assert r['status']=='PASS_STATIC_CLOSURE_NOT_RUNTIME'
