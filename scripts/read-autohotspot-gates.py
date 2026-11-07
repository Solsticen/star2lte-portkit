from pathlib import Path
import re
O=Path('/home/mkla1111/s9-port-build/port-kit/inspect/bluetooth-restore-20261008/semwifi-smali/smali/com/samsung/android/server/wifi/ap/smarttethering')
for name in ['SemWifiApSmartUtil.smali','SemWifiApSmartBleScanner.smali']:
 text=(O/name).read_text()
 for m in re.finditer(r'^\.method .*?^\.end method',text,re.M|re.S):
  t=m.group(0)
  if any(s in t for s in ['semSetSystemAppStandAloneBleMode','isNearByAutohotspotEnabled()Z','isNearByAutohotspotSupported()Z']):
   print('FILE',name)
   print('\n'.join(l for l in t.splitlines() if l.strip() and not l.strip().startswith('.line')))
