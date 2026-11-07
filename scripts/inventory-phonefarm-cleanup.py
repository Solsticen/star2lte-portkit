import json,re
from pathlib import Path
import xml.etree.ElementTree as ET
root=Path('/home/mkla1111/s9-port-build/port-kit/workspace/un1ca/out/target/star2lte/work_dir')
out=Path('/home/mkla1111/s9-port-build/port-kit/inspect/phonefarm-consistency')
out.mkdir(exist_ok=True)
services={'vendor.face_hal','sec-biometrics-face-aidl','bluetooth-1-0','vendor.bluetooth-1-0',
 'ril-daemon','cpboot-daemon','cpboot-daemon5g','imsd','imsd2','DR-daemon','BCS-daemon','SMD-daemon',
 'DIAG-daemon','portkit-boot-logcat','portkit-early-logcat'}
hal_patterns=['biometrics.face','hardware.bluetooth','hardware.radio']
files={}
def android(path):
 r=str(path.relative_to(root))
 return '/system/'+r[len('system/system/'):] if r.startswith('system/system/') else '/'+r[len('system/'):] if r.startswith('system/') else '/'+r
for p in root.rglob('*.rc'):
 if '/etc/init/' not in str(p):continue
 s=p.read_text(errors='replace')
 matches=[m for m in re.findall(r'^service\s+(\S+)\s+(.+)$',s,re.M) if m[0] in services or 'android.hardware.bluetooth@' in m[1]]
 if matches:files[android(p)]={'path':str(p),'kind':'rc','services':[m[0] for m in matches]}
for p in root.rglob('*.xml'):
 if '/etc/vintf/' not in str(p):continue
 try:e=ET.parse(p).getroot()
 except ET.ParseError:continue
 matches=[h.findtext('name','') for h in e.findall('hal') if any(x in h.findtext('name','') for x in hal_patterns)]
 if matches:files[android(p)]={'path':str(p),'kind':'vintf','hals':matches}
for name in ['system/system/build.prop','system/product/etc/build.prop','system/system/system_ext/etc/build.prop','vendor/build.prop','odm/etc/build.prop']:
 p=root/name
 if p.is_file():files[android(p)]={'path':str(p),'kind':'prop'}
report={'files':files,'disabled_services':sorted(services)}
(out/'inventory.json').write_text(json.dumps(report,indent=2))
print(json.dumps(report,indent=2))
