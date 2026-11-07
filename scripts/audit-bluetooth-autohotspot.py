from pathlib import Path
import subprocess,hashlib,json
K=Path('/home/mkla1111/s9-port-build/port-kit');U=K/'workspace/un1ca'
P=K/'workspace/custom-s947b-u14d-vrr0-20261007/tree/system/system/framework/semwifi-service.jar'
O=K/'inspect/bluetooth-restore-20261008/semwifi-smali'
if not O.exists():subprocess.run([str(U/'out/tools/bin/apktool'),'d','-r','-f',str(P),'-o',str(O)],check=True)
matches=[]
for p in O.rglob('*.smali'):
 text=p.read_text()
 if 'semSetSystemAppStandAloneBleMode' in text:
  matches.append(str(p));print('CALLER',p)
  lines=text.splitlines()
  for i,l in enumerate(lines):
   if 'semSetSystemAppStandAloneBleMode' in l:print('\n'.join(lines[max(0,i-45):i+12]))
(O.parent/'semwifi-audit.json').write_text(json.dumps({'source_sha256':hashlib.sha256(P.read_bytes()).hexdigest(),'standalone_ble_callers':matches},indent=2))
print('DECODED',O)
