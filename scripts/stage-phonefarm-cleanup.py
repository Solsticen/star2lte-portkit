import hashlib,json,re,xml.etree.ElementTree as ET
from pathlib import Path
root=Path('outputs/debug-20261006/phonefarm-consistency')
inv=json.loads((root/'live-inventory.json').read_text())
out=root/'payload';out.mkdir(exist_ok=True)
disabled=set(inv['disabled_services'])|{'sec-biometrics-face-aidl','vendor.bluetooth-1-0','portkit-keystore-probe','portkit-usb-snapshot'}
changes=[]
def stage(path,data,before=None,kind='system'):
 name=path.strip('/').replace('/','__')
 (out/name).write_bytes(data)
 changes.append({'path':path,'payload':name,'before':hashlib.sha256(before).hexdigest() if before is not None else None,
  'after':hashlib.sha256(data).hexdigest(),'kind':kind})
def propedit(s,k,v):
 lines=s.splitlines()
 indexes=[i for i,x in enumerate(lines) if x.startswith(k+'=')]
 if indexes:
  lines[indexes[-1]]=k+'='+v
  for i in reversed(indexes[:-1]):del lines[i]
 else:lines.append(k+'='+v)
 return '\n'.join(lines)+'\n'
for p,info in inv['files'].items():
 before=Path(info['baseline_file']).read_bytes()
 text=before.decode(errors='strict');new=text
 if info['kind']=='rc':
  sections=re.split(r'(?=^(?:service|on|import)\s)',text,flags=re.M)
  kept=[]
  for sec in sections:
   m=re.match(r'service\s+(\S+)',sec)
   if m and (m[1] in disabled or ('portkit' in m[1] and 'logcat' in m[1])):continue
   kept.append(sec)
  new=''.join(kept)
  for service in disabled:
   new=re.sub(r'^\s*(?:start|restart|exec_start|stop)\s+'+re.escape(service)+r'\s*$', '# Phonefarm: backend disabled by design',new,flags=re.M)
  if not new.strip():new='# Phonefarm: unsupported backend has no init service.\n'
 elif info['kind']=='vintf':
  e=ET.fromstring(text)
  for h in list(e.findall('hal')):
   if any(x in h.findtext('name','') for x in ['biometrics.face','hardware.bluetooth','hardware.radio']):e.remove(h)
  new=ET.tostring(e,encoding='unicode')+'\n'
 elif info['kind']=='prop':
  for k in re.findall(r'^(ro\.product(?:\.[^.]+)?\.model)=',new,re.M):new=propedit(new,k,'SM-G965F')
  for k in re.findall(r'^(ro\.product(?:\.[^.]+)?\.device)=',new,re.M):new=propedit(new,k,'star2lte')
  if p=='/system/build.prop':
   for k,v in {'ro.build.id':'BP2A.250605.031.A3','ro.build.version.incremental':'PORTKIT_PF_20261006',
    'ro.build.type':'userdebug','ro.build.tags':'dev-keys','ro.build.flavor':'star2ltexx-userdebug',
    'ro.build.fingerprint':'samsung/star2ltexx/star2lte:16/BP2A.250605.031.A3/PORTKIT_PF_20261006:userdebug/dev-keys',
    'ro.portkit.profile':'phonefarm','ro.radio.noril':'yes'}.items():new=propedit(new,k,v)
 if new.encode()!=before:stage(p,new.encode(),before,'vendor' if p.startswith('/vendor/') else 'system')
features=['android.hardware.biometrics.face','android.hardware.bluetooth','android.hardware.bluetooth_le',
 'android.hardware.telephony','android.hardware.telephony.cdma','android.hardware.telephony.gsm',
 'android.hardware.telephony.calling','android.hardware.telephony.data','android.hardware.telephony.messaging',
 'android.hardware.telephony.radio.access','android.hardware.telephony.subscription','android.hardware.telephony.ims','android.hardware.telephony.ims.singlereg',
 'android.software.telecom','android.hardware.nfc.ese','android.hardware.nfc.uicc',
 'android.hardware.se.omapi.ese','android.hardware.se.omapi.uicc',
 'com.google.android.feature.AICORE_SLSI','com.google.android.feature.AICORE_SLSI_S5E9945','com.samsung.android.knox.securefolder',
 'com.samsung.feature.knoxmatrix','com.samsung.android.knox.knoxmatrix']
xml='<permissions>\n'+''.join('  <unavailable-feature name="'+f+'"/>\n' for f in features)+'</permissions>\n'
stage('/system/etc/permissions/portkit-phonefarm-unsupported.xml',xml.encode())
packages=['com.samsung.sec.android.teegris.tui_service','com.sec.imsservice','com.sec.imslogger',
 'com.samsung.advp.imssettings','com.sec.android.app.bluetoothagent','com.android.bluetoothmidiservice',
 'com.samsung.knox.securefolder','com.skms.android.agent','com.samsung.android.knox.mpos']
helper='''#!/system/bin/sh
for trial in $(seq 1 90); do
 if timeout 2 cmd package list packages >/dev/null 2>&1; then break; fi
 sleep 1
done
'''
for pkg in packages:helper+=f'timeout 4 pm disable-user --user 0 {pkg} >/dev/null 2>&1 || true\n'
helper+='timeout 3 settings put global bluetooth_on 0\ntimeout 3 settings put global ble_scan_always_enabled 0\nlog -t PortkitPhonefarm "Unsupported consumers gated; standard framework retained"\n'
stage('/system/etc/portkit/phonefarm-consumers.sh',helper.encode())
rc='''service portkit_pf_consumers /system/bin/sh /system/etc/portkit/phonefarm-consumers.sh
    class late_start
    user shell
    group shell log readproc
    seclabel u:r:shell:s0
    disabled
    oneshot
on property:sys.boot_completed=1
    start portkit_pf_consumers
'''
stage('/system/etc/init/portkit-phonefarm-consumers.rc',rc.encode())
stage('/product/overlay/PhonefarmFrameworkOverlay.apk',(root/'PhonefarmFrameworkOverlay-v2.apk').read_bytes())
report={'changes':changes,'disabled_services':sorted(disabled),'unavailable_features':features,'gated_packages':packages,
 'security_version_metadata':'Preserved existing Keystore-used OS/patch values; not a patch/certification claim',
 'api_scope':'Standard telephony/phone/providers and framework classes retained; cellular RRO capabilities false',
 'status':'STAGED'}
(root/'cleanup-manifest.json').write_text(json.dumps(report,indent=2))
print(json.dumps({'files':len(changes),'packages':packages,'profile':'SM-G965F/star2lte/exynos9810 Android16 custom'},indent=2))
