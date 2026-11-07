"""Pinned official native compiler, installed only into the build workspace."""
from pathlib import Path
import hashlib, json, shutil, subprocess, urllib.request, zipfile

k=Path('/home/mkla1111/s9-port-build/port-kit')
tools=k/'workspace/native-build-tools'
tools.mkdir(exist_ok=True)
archive=tools/'android-ndk-r30-linux.zip'
expected='5107f898313790e449e87eee2183d9a20602dee9'
url='https://dl.google.com/android/repository/android-ndk-r30-linux.zip'
if not archive.exists():
    partial=archive.with_suffix('.partial')
    h=hashlib.sha1();size=0;checkpoint=0
    with urllib.request.urlopen(url,timeout=45) as response,partial.open('wb') as dest:
        while data:=response.read(4*1024*1024):
            dest.write(data);h.update(data);size+=len(data)
            if size-checkpoint>=64*1024*1024:
                print('NDK_DOWNLOAD_MIB',size//(1024*1024),flush=True);checkpoint=size
    assert size==738633529 and h.hexdigest()==expected,(size,h.hexdigest())
    partial.rename(archive)
h=hashlib.sha1()
with archive.open('rb') as f:
    while data:=f.read(8*1024*1024):h.update(data)
assert h.hexdigest()==expected
target=tools/'android-ndk-r30'
if not target.exists():
    with zipfile.ZipFile(archive) as z:
        assert z.testzip() is None
        for info in z.infolist():
            p=Path(info.filename)
            assert not p.is_absolute() and '..' not in p.parts and p.parts[0]=='android-ndk-r30'
    subprocess.run(['unzip','-q',str(archive),'-d',str(tools)],check=True)
assert (target/'toolchains/llvm/prebuilt/linux-x86_64/bin/aarch64-linux-android28-clang++').exists()
(tools/'ndk-pin.json').write_text(json.dumps(dict(url=url,sha1=expected,size=archive.stat().st_size,
    provenance='https://developer.android.com/ndk/downloads',target=str(target)),indent=2))
print('PINNED_ANDROID_NATIVE_COMPILER_READY',target,flush=True)
