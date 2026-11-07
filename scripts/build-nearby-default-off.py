"""Set Samsung Auto Hotspot's missing-setting fallback to OFF; explicit ON still works."""
from pathlib import Path
import subprocess,hashlib,zipfile,re,json,shutil
K=Path('/home/mkla1111/s9-port-build/port-kit');U=K/'workspace/un1ca'
O=K/'inspect/bluetooth-restore-20261008'
source=K/'workspace/custom-s947b-u14d-vrr0-20261007/tree/system/system/framework/semwifi-service.jar'
assert hashlib.sha256(source.read_bytes()).hexdigest()=='29b3233c3e3068f831b790d59d59ae8c1cc481ab0b01b8922a3b886c6d6485c4'
W=O/'semwifi-nearby-default-off'
if not W.exists():shutil.copytree(O/'semwifi-smali',W)
p=W/'smali/com/samsung/android/server/wifi/ap/smarttethering/SemWifiApSmartUtil.smali'
baseline=(O/'semwifi-smali'/p.relative_to(W)).read_text()
m=re.search(r'^\.method isNearByAutohotspotEnabled\(\)Z.*?^\.end method',baseline,re.M|re.S)
assert m
old=m.group(0)
assert old.count('const/4 v1, 0x1')==1 and old.count('    move-result p0')==1
new=old.replace('const/4 v1, 0x1','const/4 v1, 0x0').replace('    move-result p0','    move-result p0\n\n    # Preserve explicit enabled=1 while using missing-setting default=0.\n    const/4 v1, 0x1').replace('"default value : "','"expected enabled value : "')
p.write_text(baseline[:m.start()]+new+baseline[m.end():])
changed=[]
for f in (O/'semwifi-smali').rglob('*.smali'):
 if f.read_bytes()!=(W/f.relative_to(O/'semwifi-smali')).read_bytes():changed.append(str(f.relative_to(O/'semwifi-smali')))
assert changed==[str(p.relative_to(W))],changed
subprocess.run([str(U/'out/tools/bin/apktool'),'b','-j','4',str(W),'-o',str(O/'semwifi-nearby-built.jar')],check=True)
target=O/'semwifi-service-nearby-default-off.jar'
with zipfile.ZipFile(source) as orig,zipfile.ZipFile(O/'semwifi-nearby-built.jar') as built,zipfile.ZipFile(target,'w') as dest:
 for i in orig.infolist():dest.writestr(i,built.read(i.filename) if i.filename=='classes.dex' else orig.read(i.filename))
 dest.comment=orig.comment
with zipfile.ZipFile(source) as orig,zipfile.ZipFile(target) as dest:
 assert orig.namelist()==dest.namelist()
 assert all(orig.read(n)==dest.read(n) for n in orig.namelist() if n!='classes.dex')
report={'before_sha256':hashlib.sha256(source.read_bytes()).hexdigest(),'after_sha256':hashlib.sha256(target.read_bytes()).hexdigest(),'changed_class':changed,'changed_method':'isNearByAutohotspotEnabled()Z','change':'Missing setting returns false; explicit 1 still returns true','all_other_smali_identical':True,'all_other_zip_entries_identical':True}
(O/'nearby-default-off-lock.json').write_text(json.dumps(report,indent=2))
print(json.dumps(report,indent=2))
