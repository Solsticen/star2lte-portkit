"""Build a system RRO for genuine no-cellular capability, no framework API removal."""
from pathlib import Path
import subprocess
kit=Path('/home/mkla1111/s9-port-build/port-kit')
u=kit/'workspace/un1ca'
out=kit/'inspect/phonefarm-consistency'
(out/'rro/res/values').mkdir(parents=True,exist_ok=True)
(out/'rro/AndroidManifest.xml').write_text('''<manifest xmlns:android="http://schemas.android.com/apk/res/android" package="com.portkit.phonefarm.framework" android:versionCode="1" android:versionName="1">
<uses-sdk android:minSdkVersion="28" android:targetSdkVersion="28"/>
<overlay android:targetPackage="android" android:isStatic="true" android:priority="999"/>
<application android:hasCode="false" android:label="Phonefarm capability profile"/>
</manifest>''')
(out/'rro/res/values/config.xml').write_text('''<resources>
<bool name="config_voice_capable">false</bool>
<bool name="config_sms_capable">false</bool>
<bool name="config_mobile_data_capable">false</bool>
</resources>''')
aapt=u/'external/apktool/brut.apktool/apktool-lib/build/resources/main/prebuilt/linux/aapt2'
aapt.chmod(0o755)
subprocess.run([str(aapt),'compile','--dir',str(out/'rro/res'),'-o',str(out/'rro/compiled.zip')],check=True)
subprocess.run([str(aapt),'link','-o',str(out/'rro/unsigned.apk'),'--manifest',str(out/'rro/AndroidManifest.xml'),
 '-I',str(u/'out/target/star2lte/work_dir/system/system/framework/framework-res.apk'),
 '--auto-add-overlay',str(out/'rro/compiled.zip')],check=True)
keys=u/'external/android-tools/vendor/build/target/product/security'
subprocess.run([str(u/'out/tools/bin/signapk'),str(keys/'testkey.x509.pem'),str(keys/'testkey.pk8'),
 str(out/'rro/unsigned.apk'),str(out/'PhonefarmFrameworkOverlay.apk')],check=True)
print('PHONEFARM_RRO_BUILT_NO_SHARED_UID_NO_PERMISSIONS')
