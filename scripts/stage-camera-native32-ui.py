"""Prepare missing ARM32 UI closure; no device or ROM changes."""
from pathlib import Path
import subprocess, zipfile, hashlib, re, json, tarfile
k=Path('/home/mkla1111/s9-port-build/port-kit')
w=k/'workspace/un1ca/out/target/star2lte/work_dir'
source=k/'workspace/un1ca/unica/patches/exynos9810_device_stack/embedded/exynos9810_legacy_port/device_port/patches/general_fixes/system/lib'
out=k/'inspect/camera-native32-ui';out.mkdir(exist_ok=True)
img=out/'vndk33-payload.img'
if not img.exists():
    with zipfile.ZipFile(w/'system/system/system_ext/apex/com.android.vndk.v33.apex') as z:
        img.write_bytes(z.read('apex_payload.img'))
vndk=out/'vndk-lib';vndk.mkdir(exist_ok=True)
subprocess.run(['debugfs','-R',f'rdump /lib {vndk}',str(img)],check=True,stdout=subprocess.DEVNULL)
vndk=vndk/'lib'
payload=out/'payload';payload.mkdir(exist_ok=True)
existing=set(p.name for p in (w/'system/system/lib/native32').glob('*.so'))
# Bionic runtime and coherent Binder/base libraries are already installed.
existing.update('libc.so libm.so libdl.so libdl_android.so libc++.so libbinder.so libutils.so libcutils.so libbase.so libprocessgroup.so libapexsupport.so libbinder_ndk.so liblog.so libsync.so libz.so libvndksupport.so libcgrouprc.so'.split())
# These two exact VNDK interfaces are already linked by the system namespace.
existing.update(['libhidlbase.so','libhardware.so'])
records={}
def collect(name):
    if name in records or name in existing:return
    src=source/name
    if not src.is_file():src=vndk/name
    assert src.is_file(),name
    data=src.read_bytes();assert data[:6]==b'\x7fELF\x01\x01' and int.from_bytes(data[18:20],'little')==40,name
    needed=re.findall(r'\(NEEDED\).*?\[(.*?)\]',subprocess.check_output(['readelf','-d',str(src)],text=True))
    records[name]={'source':str(src),'sha256':hashlib.sha256(data).hexdigest(),'size':len(data),'needed':needed}
    (payload/name).write_bytes(data)
    for dep in needed:collect(dep)
collect('libui.so')
r={'status':'OFFLINE_CANDIDATE_REQUIRES_ACTUAL_LOADER_SYMBOL_GATE','files':records,'existing_dependencies':sorted(existing),'scope':'Only add missing private ARM32 UI dependencies; no linker permission or namespace change'}
(out/'manifest.json').write_text(json.dumps(r,indent=2)+'\n')
(out/'payload.tsv').write_text(''.join(f'{name}|{v["sha256"]}\n' for name,v in records.items()))
with tarfile.open(k/'inspect/camera-native32-ui.tar','w') as a:
    for name in sorted(records):a.add(payload/name,arcname=name)
    a.add(out/'payload.tsv',arcname='payload.tsv')
print('STAGED',len(records),'BYTES',sum(v['size'] for v in records.values()))
