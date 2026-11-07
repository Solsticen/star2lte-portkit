from pathlib import Path
import subprocess,zipfile
K=Path('/home/mkla1111/s9-port-build/port-kit');U=K/'workspace/un1ca';R=K/'inspect/phonefarm-consistency'
A=K/'inspect/bluetooth-restore-20261008/app-probe';A.mkdir(parents=True,exist_ok=True)
for d in ('classes','dex'):(A/d).mkdir(exist_ok=True)
(A/'AndroidManifest.xml').write_text('''<manifest xmlns:android="http://schemas.android.com/apk/res/android" package="com.portkit.bluetoothprobe" android:versionCode="1"><uses-sdk android:minSdkVersion="28" android:targetSdkVersion="35"/><uses-permission android:name="android.permission.BLUETOOTH" android:maxSdkVersion="30"/><uses-permission android:name="android.permission.BLUETOOTH_ADMIN" android:maxSdkVersion="30"/><uses-permission android:name="android.permission.BLUETOOTH_CONNECT"/><uses-permission android:name="android.permission.BLUETOOTH_SCAN" android:usesPermissionFlags="neverForLocation"/><uses-feature android:name="android.hardware.bluetooth" android:required="false"/><application android:hasCode="true" android:label="PortKit disposable Bluetooth probe"/><instrumentation android:name="com.portkit.bluetoothprobe.BluetoothAppProbe" android:targetPackage="com.portkit.bluetoothprobe"/></manifest>''')
subprocess.run(['javac','-source','8','-target','8','-cp',str(R/'android-36.jar'),'-d',str(A/'classes'),str(K/'scripts/BluetoothAppProbe.java')],check=True)
classes=[str(p) for p in (A/'classes').rglob('*.class')]
subprocess.run(['java','-cp',str(K/'inspect/keystore-probe/r8-8.3.37.jar'),'com.android.tools.r8.D8','--min-api','28','--lib',str(R/'android-36.jar'),'--output',str(A/'dex')]+classes,check=True)
aapt=U/'external/apktool/brut.apktool/apktool-lib/build/resources/main/prebuilt/linux/aapt2'
subprocess.run([str(aapt),'link','-o',str(A/'unsigned.apk'),'--manifest',str(A/'AndroidManifest.xml'),'-I',str(R/'android-36.jar')],check=True)
with zipfile.ZipFile(A/'unsigned.apk','a',compression=zipfile.ZIP_DEFLATED) as z:z.write(A/'dex/classes.dex','classes.dex')
J=(K/'workspace/apksig-helper/apksig-classpath.txt').read_text().strip()
subprocess.run(['java','-cp',J+':'+str(K/'workspace/apksig-helper'),'SignDiagnosticOverlay',str(A/'unsigned.apk'),str(A/'bluetooth-app-probe.apk'),str(U/'security/aosp_testkey.pk8'),str(U/'security/aosp_testkey.x509.pem')],check=True)
print(A/'bluetooth-app-probe.apk')
