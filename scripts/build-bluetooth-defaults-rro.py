"""Build a resource-only default-OFF overlay; no Bluetooth capability stub."""
from pathlib import Path
import subprocess, hashlib
K=Path('/home/mkla1111/s9-port-build/port-kit')
U=K/'workspace/un1ca'
T=K/'workspace/custom-s947b-u14d-vrr0-20261007/tree'
O=K/'inspect/bluetooth-restore-20261008'
(O/'rro/res/values').mkdir(parents=True,exist_ok=True)
(O/'rro/AndroidManifest.xml').write_text('''<manifest xmlns:android="http://schemas.android.com/apk/res/android" package="com.portkit.phonefarm.bluetoothdefaults" android:versionCode="1" android:versionName="1">
<uses-sdk android:minSdkVersion="28" android:targetSdkVersion="28"/>
<overlay android:targetPackage="com.android.providers.settings" android:isStatic="true" android:priority="999"/>
<application android:hasCode="false" android:label="Phonefarm Bluetooth defaults"/>
</manifest>''')
(O/'rro/res/values/config.xml').write_text('<resources><bool name="def_bluetooth_on">false</bool></resources>\n')
A=U/'external/apktool/brut.apktool/apktool-lib/build/resources/main/prebuilt/linux/aapt2'
subprocess.run([str(A),'compile','--dir',str(O/'rro/res'),'-o',str(O/'rro/compiled.zip')],check=True)
subprocess.run([str(A),'link','-o',str(O/'rro/unsigned.apk'),'--manifest',str(O/'rro/AndroidManifest.xml'),'-I',str(T/'system/system/framework/framework-res.apk'),'--no-resource-deduping','--no-resource-removal','--auto-add-overlay',str(O/'rro/compiled.zip')],check=True)
J=(K/'workspace/apksig-helper/apksig-classpath.txt').read_text().strip()
subprocess.run(['java','-cp',J+':'+str(K/'workspace/apksig-helper'),'SignDiagnosticOverlay',str(O/'rro/unsigned.apk'),str(O/'PhonefarmBluetoothDefaults.apk'),str(U/'security/aosp_testkey.pk8'),str(U/'security/aosp_testkey.x509.pem')],check=True)
print('RRO_SHA256',hashlib.sha256((O/'PhonefarmBluetoothDefaults.apk').read_bytes()).hexdigest())
subprocess.run([str(A),'dump','badging',str(O/'PhonefarmBluetoothDefaults.apk')],check=True)
