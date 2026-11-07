"""Build portable Windows installer with Tk, pinned engine and tested ADB."""
from pathlib import Path
import hashlib
import json
import os
import shutil
import subprocess
import sys
import zipfile

root = Path(__file__).resolve().parents[2]
source = root / 'port-kit/scripts'
base_release = root / 'outputs/universal-fn-20261007'
release = Path(os.environ.get('PORTKIT_RELEASE_DIR', str(base_release))).resolve()
build = root / 'work/installer-ui-build'
dist = release / 'installer-ui'
assert root.resolve() in dist.resolve().parents
assert dist.resolve().name == 'installer-ui'
build.mkdir(parents=True, exist_ok=True)
release.mkdir(parents=True, exist_ok=True)
engine = (source/'deploy-universal.py').read_text(encoding='utf-8')
engine = engine.replace('EXPECTED_RELEASE_SHA256 = None', "EXPECTED_RELEASE_SHA256 = 'e5f54f2dc0e53d7a138545ad7126e0ecf612953ab980b1601cbf688c6d946333'")
(build/'portkit_deploy.py').write_text(engine, encoding='utf-8')
for name in ('portkit_installer.py','portkit_installer_core.py'):
    shutil.copy2(source/name, build/name)
subprocess.run([sys.executable,'-m','PyInstaller','--noconfirm','--clean','--onedir','--windowed',
                '--name','PortKit-Installer','--distpath',str(dist),
                '--workpath',str(build/'pyinstaller-work'),'--specpath',str(build),
                '--paths',str(build),str(build/'portkit_installer.py')],check=True)
portable=dist/'PortKit-Installer'
adb_src=root/'work/platform-tools-35.0.2/platform-tools'
(portable/'adb').mkdir(exist_ok=True)
for name in ('adb.exe','AdbWinApi.dll','AdbWinUsbApi.dll','libwinpthread-1.dll','NOTICE.txt','source.properties'):
    shutil.copy2(adb_src/name,portable/'adb'/name)
(portable/'bootstrap').mkdir(exist_ok=True)
shutil.copy2(base_release/'bootstrap/sgdisk-static',portable/'bootstrap/sgdisk-static')
for name in ('README-UI.md','QUALIFICATION.md'):
    shutil.copy2(release/name,portable/name)
src=portable/'source';src.mkdir(exist_ok=True)
for name in ('portkit_installer.py','portkit_installer_core.py','portkit_deploy.py'):
    shutil.copy2(build/name,src/name)
shutil.copy2(build/'portkit_deploy.py',src/'deploy-universal.py')
for name in ('build-installer-ui.py','test-installer-ui.py'):
    shutil.copy2(source/name,src/name)
lock={str(p.relative_to(portable)).replace('\\','/'):hashlib.sha256(p.read_bytes()).hexdigest()
      for p in portable.rglob('*') if p.is_file() and p.name!='files.sha256.json'}
(portable/'files.sha256.json').write_text(json.dumps(lock,indent=2),encoding='utf-8')
archive=release/'PortKit-Installer-Windows.zip'
with zipfile.ZipFile(archive,'w',zipfile.ZIP_DEFLATED,compresslevel=6) as z:
    for p in sorted(portable.rglob('*')):
        if p.is_file():z.write(p,str(p.relative_to(dist)))
with zipfile.ZipFile(archive) as z:
    assert z.testzip() is None
    for name,expected in lock.items():
        assert hashlib.sha256(z.read('PortKit-Installer/'+name)).hexdigest()==expected
record={'file':archive.name,'size':archive.stat().st_size,'sha256':hashlib.sha256(archive.read_bytes()).hexdigest(),
        'exe_sha256':lock['PortKit-Installer.exe'],'engine_sha256':lock['source/portkit_deploy.py'],
        'rom_sha256':'e5f54f2dc0e53d7a138545ad7126e0ecf612953ab980b1601cbf688c6d946333',
        'external_rom_mode':True,'external_transport_chunks':8,
        'external_target_models':sorted(('SM-G965F','SM-G965N')),
        'bundle_crc_and_hashes':'PASS','rom_included':False,'adb_version':'35.0.2',
        'private_device_state_included':False,'windows_code_signature':'UNSIGNED'}
(release/'installer-ui-build.json').write_text(json.dumps(record,indent=2),encoding='utf-8')
print(json.dumps(record,indent=2))
