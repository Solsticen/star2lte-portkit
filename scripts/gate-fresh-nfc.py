"""Apply the authorized NFC unsupported profile to generated images, not userdata."""
import hashlib
import json
import os
import re
import shutil
import subprocess
import xml.etree.ElementTree as ET
from pathlib import Path
K=Path('/home/mkla1111/s9-port-build/port-kit');R=K/'workspace/fresh-g965n';M=R/'mounts';P=R/'nfc-off-payload'
P.mkdir(exist_ok=True)
record=json.loads((R/'build-manifest.json').read_text())
assert record['model']=='SM-G965N'
assert not record.get('nfc_unsupported'), 'Already gated; preserve evidence'
def sha(path):
    h=hashlib.sha256()
    with path.open('rb') as f:
        while b:=f.read(8*1024*1024):h.update(b)
    return h.hexdigest()
def run(*args):subprocess.run(list(map(str,args)),check=True)
history=R/'images-before-nfc-off';history.mkdir(exist_ok=True)
for name in ('system','vendor','odm'):
    path=R/'images'/(name+'.img')
    assert sha(path)==record['payloads'][name]['sha256']
    dest=history/path.name
    assert not dest.exists()
    run('cp','--reflink=auto',path,dest)
changes=[];mounted=[]
def replace(path,text):
    before=sha(path);st=path.stat();attrs={a:os.getxattr(path,a) for a in os.listxattr(path)}
    with path.open('w') as f:f.write(text);f.flush();os.fsync(f.fileno())
    now=path.stat();assert (st.st_ino,st.st_uid,st.st_gid,st.st_mode,attrs)==(now.st_ino,now.st_uid,now.st_gid,now.st_mode,{a:os.getxattr(path,a) for a in os.listxattr(path)})
    relative=str(path.relative_to(M));flat=relative.replace('/','__')
    shutil.copyfile(path,P/flat)
    changes.append({'path':relative,'before':before,'after':sha(path),'payload':flat})
try:
    for name in ('system','vendor','odm'):
        run('mount','-o','loop,rw',R/'images'/(name+'.img'),M/name);mounted.append(M/name)
    system=M/'system/system'
    for directory,source in [('NfcNci','NfcNci.before.apk'),('SecNfc','SecNfc.before.apk')]:
        path=system/'priv-app'/directory
        assert path.is_dir() and not path.is_symlink() and path.resolve().parent== (system/'priv-app').resolve()
        apk=path/(directory+'.apk')
        assert sha(apk)==sha(R/'input'/source)
        changes.append({'removed_directory':'system/system/priv-app/'+directory,'apk_sha256':sha(apk)})
        shutil.rmtree(path)
    unsupported=system/'etc/permissions/portkit-phonefarm-unsupported.xml'
    text=unsupported.read_text();root=ET.fromstring(text)
    existing={e.attrib.get('name') for e in root.findall('unavailable-feature')}
    names=['android.hardware.nfc','android.hardware.nfc.any','android.hardware.nfc.hce','android.hardware.nfc.hcef',
           'android.hardware.nfc.ese','android.hardware.nfc.uicc','com.sec.feature.nfc_authentication',
           'com.sec.feature.nfc_authentication_cover','com.sec.feature.cover.nfcledcover']
    closing='</'+root.tag+'>'
    additions=''.join('  <unavailable-feature name="'+name+'"/>\n' for name in names if name not in existing)
    assert text.count(closing)==1
    replace(unsupported,text.replace(closing,additions+closing))
    floating=system/'etc/floating_feature.xml';text=floating.read_text()
    for tag,value in [('SEC_FLOATING_FEATURE_NFC_SUPPORT_DEFAULT_AID_ROUTE','FALSE'),('SEC_FLOATING_FEATURE_NFC_SUPPORT_DEFAULT_NFC_METHOD','FALSE'),('SEC_FLOATING_FEATURE_FRAMEWORK_CONFIG_NFC_LED_COVER_LEVEL','0')]:
        text,count=re.subn('(<'+tag+'>)[^<]*(</'+tag+'>)',lambda m:m[1]+value+m[2],text)
        assert count==1
    replace(floating,text)
    for path in (M/'vendor/etc/init/sec.android.hardware.nfc@1.2-service.rc',M/'vendor/etc/init/init.nfc.samsung.rc'):
        replace(path,'# PortKit phonefarm: NFC unsupported by design. No backend started.\n')
    manifest=M/'vendor/etc/vintf/manifest/sec.android.hardware.nfc@1.2-service.xml'
    text=manifest.read_text();root=ET.fromstring(text)
    assert {e.findtext('name') for e in root.findall('hal')}=={'android.hardware.nfc','vendor.samsung.hardware.nfc'}
    for entry in list(root.findall('hal')):root.remove(entry)
    replace(manifest,ET.tostring(root,encoding='unicode')+'\n')
    # Remove the corresponding hardware advertisements from every permissions
    # partition. Library declarations and framework NFC classes remain intact.
    for mount in mounted:
        for directory in mount.rglob('permissions'):
            if not directory.is_dir() or directory.is_symlink():continue
            for path in directory.glob('*.xml'):
                if path.is_symlink() or path==unsupported:continue
                try:root=ET.fromstring(path.read_text())
                except ET.ParseError:continue
                removed=[e for e in root.findall('feature') if 'nfc' in e.attrib.get('name','').lower()]
                if not removed:continue
                for entry in removed:root.remove(entry)
                replace(path,ET.tostring(root,encoding='unicode')+'\n')
    assert sha(system/'framework/services.jar')=='3fbc61950b2478e61b00bfba73f21501e0a080bf8e2dcd5ae0b3e14d601daae8'
    assert sha(system/'bin/init')=='1d84c4adb9e447596f63d93fc36cb57606d98d62518a9ae6b11bbabd55e5fabf'
finally:
    for mount in reversed(mounted):run('umount',mount)
for name in ('system','vendor','odm'):
    path=R/'images'/(name+'.img');run('e2fsck','-fn',path)
    record['payloads'][name]['sha256']=sha(path)
record['nfc_unsupported']={'user_authorized':True,'framework_retained':True,'backend_declared':False,'changes':changes,'device_test':'PENDING'}
record['fresh_boot_tested']=False
(R/'build-manifest.json').write_text(json.dumps(record,indent=2))
(P/'nfc-off-manifest.json').write_text(json.dumps(record['nfc_unsupported'],indent=2))
print('NFC_UNSUPPORTED_IMAGES_READY',flush=True)
