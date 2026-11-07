"""Stage real ARM32 public EGL wrappers and required dependencies."""
from pathlib import Path
import json, hashlib, re, subprocess, tarfile
k=Path('/home/mkla1111/s9-port-build/port-kit');w=k/'workspace/un1ca/out/target/star2lte/work_dir'
source=k/'workspace/un1ca/unica/patches/exynos9810_device_stack/embedded/exynos9810_legacy_port/device_port/patches/general_fixes/system/lib'
vndk=k/'inspect/camera-native32-ui/vndk-lib/lib'
out=k/'inspect/omx-native32-egl';out.mkdir(exist_ok=True);payload=out/'payload';payload.mkdir(exist_ok=True)
existing=set('libc.so libm.so libdl.so libdl_android.so libc++.so libbinder.so libutils.so libcutils.so libbase.so libprocessgroup.so libapexsupport.so libbinder_ndk.so liblog.so libsync.so libz.so libvndksupport.so libcgrouprc.so libnativewindow.so libhidlbase.so libhardware.so'.split())
existing.update(json.loads((k/'inspect/camera-native32-ui/manifest.json').read_text())['files'])
records={}
def collect(name):
    if name in existing or name in records:return
    src=source/name
    if not src.is_file():src=vndk/name
    assert src.is_file(),name
    data=src.read_bytes();assert data[:6]==b'\x7fELF\x01\x01' and int.from_bytes(data[18:20],'little')==40,name
    needed=re.findall(r'\(NEEDED\).*?\[(.*?)\]',subprocess.check_output(['readelf','-d',str(src)],text=True))
    records[name]={'source':str(src),'sha256':hashlib.sha256(data).hexdigest(),'size':len(data),'needed':needed}
    (payload/name).write_bytes(data)
    for n in needed:collect(n)
for n in ['libEGL.so','libGLESv1_CM.so','libGLESv2.so','libGLESv3.so']:collect(n)
conf=k/'overlay/unica/mods/zzzzzzzzzz_native32_compat/ld.config.arm.txt';raw=conf.read_bytes()
assert hashlib.sha256(raw).hexdigest()=='ccd73f8bd61854bae47871a029b8ad1bbf0727726561934b1a555c940f2b4b5a'
suffix=b':libEGL.so:libGLESv1_CM.so:libGLESv2.so:libGLESv3.so'
new=re.sub(rb'^(namespace\.(?:default|vndk)\.link\.system\.shared_libs\s*=\s*[^\n]*)$',lambda m:m[1]+suffix,raw,flags=re.M)
assert new.count(suffix)==2
(out/'ld.config.arm.txt').write_bytes(new)
(out/'payload.tsv').write_text(''.join(f'{n}|{v["sha256"]}\n' for n,v in records.items()))
r={'status':'OFFLINE_REQUIRES_LOADER_SYMBOL_RUNTIME_GATES','files':records,'config_sha256':hashlib.sha256(new).hexdigest(),'manifest_sha256':hashlib.sha256((out/'payload.tsv').read_bytes()).hexdigest(),'scope':'Four genuine public NDK EGL/GLES exports into existing system namespace; no private service, AIDL or TA ACL changes'}
(out/'manifest.json').write_text(json.dumps(r,indent=2)+'\n')
with tarfile.open(k/'inspect/omx-native32-egl.tar','w') as a:
    for n in sorted(records):a.add(payload/n,arcname=n)
    for n in ['payload.tsv','ld.config.arm.txt']:a.add(out/n,arcname=n)
print('STAGED',len(records),'BYTES',sum(v['size'] for v in records.values()),'TSV',r['manifest_sha256'],'CONFIG',r['config_sha256'])
