"""Resource-only cellular trial; no phone access or framework JAR mutation."""
from pathlib import Path
import hashlib, json, subprocess, xml.etree.ElementTree as ET
K=Path('/home/mkla1111/s9-port-build/port-kit')
U=K/'workspace/un1ca'
T=K/'workspace/custom-s947b-u14d-vrr0-bt6-1-20261009/tree'
O=K/'inspect/sim-restore-20261009/framework-phase-b'
O.mkdir(parents=True,exist_ok=True)
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
old=T/'system/product/overlay/PhonefarmFrameworkOverlay.apk'
assert sha(old)=='af99c087ed40d91cd4518d40c6a8583f3f022b933aa9533b17a17deaebd3bead'
(O/'rro/res/values').mkdir(parents=True,exist_ok=True)
(O/'rro/AndroidManifest.xml').write_text('''<manifest xmlns:android="http://schemas.android.com/apk/res/android" package="com.portkit.phonefarm.framework" android:versionCode="1" android:versionName="1">
<uses-sdk android:minSdkVersion="28" android:targetSdkVersion="28"/>
<overlay android:targetPackage="android" android:isStatic="true" android:priority="999"/>
<application android:hasCode="false" android:label="Phonefarm cellular capability profile"/>
</manifest>''')
(O/'rro/res/values/config.xml').write_text('''<resources>
<bool name="config_voice_capable">true</bool>
<bool name="config_sms_capable">true</bool>
<bool name="config_mobile_data_capable">true</bool>
</resources>''')
A=U/'external/apktool/brut.apktool/apktool-lib/build/resources/main/prebuilt/linux/aapt2'
subprocess.run([str(A),'compile','--dir',str(O/'rro/res'),'-o',str(O/'rro/compiled.zip')],check=True)
subprocess.run([str(A),'link','-o',str(O/'rro/unsigned.apk'),'--manifest',str(O/'rro/AndroidManifest.xml'),
 '-I',str(T/'system/system/framework/framework-res.apk'),'--auto-add-overlay',str(O/'rro/compiled.zip')],check=True)
J=(K/'workspace/apksig-helper/apksig-classpath.txt').read_text().strip()+':'+str(K/'workspace/apksig-helper')
keys=U/'external/android-tools/vendor/build/target/product/security'
new=O/'PhonefarmFrameworkOverlay.apk'
subprocess.run(['java','-cp',J,'SignDiagnosticOverlay',str(O/'rro/unsigned.apk'),str(new),
 str(keys/'testkey.pk8'),str(keys/'testkey.x509.pem')],check=True)
oldcert=subprocess.check_output(['java','-cp',J,'ApkSignerDigest',str(old)],text=True)
newcert=subprocess.check_output(['java','-cp',J,'ApkSignerDigest',str(new)],text=True)
(O/'old-certificate.txt').write_text(oldcert)
(O/'new-certificate.txt').write_text(newcert)
dump=subprocess.check_output([str(A),'dump','resources',str(new)],text=True)
(O/'resources.txt').write_text(dump)
for name in ('config_voice_capable','config_sms_capable','config_mobile_data_capable'):
 assert name in dump
before=T/'system/system/etc/permissions/portkit-phonefarm-unsupported.xml'
assert sha(before)=='72bd551be92c36d29194f011b89a40a91e2471493518f96534e93370b8177a83'
tree=ET.fromstring(before.read_bytes())
remove={'android.hardware.telephony','android.hardware.telephony.gsm','android.hardware.telephony.calling',
 'android.hardware.telephony.data','android.hardware.telephony.messaging','android.hardware.telephony.radio.access',
 'android.hardware.telephony.subscription','android.software.telecom'}
found={node.attrib.get('name') for node in tree if node.tag=='unavailable-feature'}
assert remove <= found
for node in list(tree):
 if node.tag=='unavailable-feature' and node.attrib.get('name') in remove:tree.remove(node)
ET.indent(tree,space='  ')
outxml=O/'portkit-phonefarm-unsupported.xml'
outxml.write_bytes(ET.tostring(tree,encoding='utf-8')+b'\n')
remain={node.attrib.get('name') for node in tree if node.tag=='unavailable-feature'}
assert remain==found-remove
assert {'android.hardware.telephony.ims','android.hardware.telephony.cdma','android.hardware.hardware_keystore'}<=remain
report=dict(status='OFFLINE_PHASE_B_NOT_INSTALLED',rro_before_sha256=sha(old),rro_after_sha256=sha(new),
 xml_before_sha256=sha(before),xml_after_sha256=sha(outxml),removed_only=sorted(remove),retained_unavailable=sorted(remain),
 framework_jars_unchanged=True,ims_still_unsupported=True,new_5g_or_esim_claim=False)
(O/'build-lock.json').write_text(json.dumps(report,indent=2))
print(json.dumps(report,indent=2),flush=True)
