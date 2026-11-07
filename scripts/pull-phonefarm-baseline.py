
from pathlib import Path as _DeviceMarkerPath
_device_markers = _DeviceMarkerPath(__file__).resolve().parents[1].joinpath('private/device-markers.txt').read_text(encoding='ascii').splitlines()
if len(_device_markers) != 3 or any(len(v.strip()) < 8 for v in _device_markers):
    raise RuntimeError('Restore private/device-markers.txt with the three original device markers')
DEVICE_SERIAL_F, DEVICE_SERIAL_N = (v.strip() for v in _device_markers[:2])
import json,subprocess
from pathlib import Path
root=Path('outputs/debug-20261006/phonefarm-consistency')
inv=json.loads((root/'inventory.json').read_text(encoding='utf-8-sig'))
extra=['/system/etc/init/portkit-boot-logcat.rc','/system/etc/init/portkit-early-logcat.rc','/system/etc/init/portkit-keystore-probe.rc','/system/etc/init/portkit-usb-snapshot.rc']
for p in extra:inv['files'][p]={'kind':'rc','services':[]}
base=root/'baseline';base.mkdir(exist_ok=True)
absent=[];existing={}
for p,info in inv['files'].items():
 dst=base/p.strip('/').replace('/','__')
 recovery=p.replace('/system/','/system_root/system/',1) if p.startswith('/system/') else p.replace('/product/','/system_root/product/',1) if p.startswith('/product/') else p
 r=subprocess.run([r'C:\adb\adb.exe','-s',DEVICE_SERIAL_F,'pull',recovery,str(dst)],capture_output=True,timeout=12)
 if r.returncode:
  if b'No such file' in r.stderr:absent.append(p);continue
  raise RuntimeError(r.stderr.decode())
 existing[p]=dict(info,baseline_file=str(dst))
(root/'live-inventory.json').write_text(json.dumps({'files':existing,'absent':absent,'disabled_services':inv['disabled_services']},indent=2))
print(json.dumps({'captured':len(existing),'absent':absent},indent=2))
