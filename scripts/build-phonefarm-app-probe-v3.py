from pathlib import Path
import subprocess,zipfile
K=Path('/home/mkla1111/s9-port-build/port-kit');U=K/'workspace/un1ca';R=K/'inspect/phonefarm-consistency';A=R/'app-probe-nfc';A.mkdir(exist_ok=True)
for d in ('classes','dex'):(A/d).mkdir(exist_ok=True)
(A/'AndroidManifest.xml').write_text('<manifest xmlns:android="http://schemas.android.com/apk/res/android" package="com.portkit.capabilityprobe.v2" android:versionCode="3"><uses-sdk android:minSdkVersion="28" android:targetSdkVersion="35"/><application android:hasCode="true" android:label="Portkit disposable capability probe"/><instrumentation android:name="com.portkit.capabilityprobe.PhonefarmAppProbe" android:targetPackage="com.portkit.capabilityprobe.v2"/></manifest>')
subprocess.run(['javac','-source','8','-target','8','-cp',str(R/'android-36.jar'),'-d',str(A/'classes'),str(K/'scripts/PhonefarmAppProbe.java')],check=True)
subprocess.run(['java','-cp',str(K/'inspect/keystore-probe/r8-8.3.37.jar'),'com.android.tools.r8.D8','--min-api','28','--lib',str(R/'android-36.jar'),'--output',str(A/'dex'),str(A/'classes/com/portkit/capabilityprobe/PhonefarmAppProbe.class')],check=True)
aapt=U/'external/apktool/brut.apktool/apktool-lib/build/resources/main/prebuilt/linux/aapt2'
if (A/'unsigned.apk').exists():(A/'unsigned.apk').unlink()
subprocess.run([str(aapt),'link','-o',str(A/'unsigned.apk'),'--manifest',str(A/'AndroidManifest.xml'),'-I',str(R/'android-36.jar')],check=True)
with zipfile.ZipFile(A/'unsigned.apk','a',compression=zipfile.ZIP_DEFLATED) as z:z.write(A/'dex/classes.dex','classes.dex')
J=(K/'workspace/apksig-helper/apksig-classpath.txt').read_text().strip()
subprocess.run(['java','-cp',J+':'+str(K/'workspace/apksig-helper'),'SignDiagnosticOverlay',str(A/'unsigned.apk'),str(R/'phonefarm-app-probe-v3.apk'),str(U/'security/aosp_testkey.pk8'),str(U/'security/aosp_testkey.x509.pem')],check=True)
