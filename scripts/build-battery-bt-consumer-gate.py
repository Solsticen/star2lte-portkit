from pathlib import Path
import subprocess,zipfile,hashlib,json
K=Path('/home/mkla1111/s9-port-build/port-kit');R=K/'inspect/phonefarm-consistency';U=K/'workspace/un1ca'
p=R/'services-current-smali/smali_classes2/com/android/server/power/stats/BatteryExternalStatsWorker.smali';s=p.read_text()
old='    :cond_2\n    invoke-static {}, Landroid/bluetooth/BluetoothAdapter;->getDefaultAdapter()Landroid/bluetooth/BluetoothAdapter;'
new='    :cond_2\n    iget-object v8, v1, Lcom/android/server/power/stats/BatteryExternalStatsWorker;->mInjector:Lcom/android/server/power/stats/BatteryExternalStatsWorker$Injector;\n    iget-object v8, v8, Lcom/android/server/power/stats/BatteryExternalStatsWorker$Injector;->mContext:Landroid/content/Context;\n    invoke-virtual {v8}, Landroid/content/Context;->getPackageManager()Landroid/content/pm/PackageManager;\n    move-result-object v8\n    const-string v9, "android.hardware.bluetooth"\n    invoke-virtual {v8, v9}, Landroid/content/pm/PackageManager;->hasSystemFeature(Ljava/lang/String;)Z\n    move-result v8\n    if-eqz v8, :cond_3\n    invoke-static {}, Landroid/bluetooth/BluetoothAdapter;->getDefaultAdapter()Landroid/bluetooth/BluetoothAdapter;'
assert s.count(old)==1;s=s.replace(old,new);p.write_text(s)
# Preserve and compare every KG smali byte against the previously decoded current pair.
kg=R/'services-current-smali/smali_classes2/com/samsung/android/knoxguard'
before={str(f.relative_to(kg)):hashlib.sha256(f.read_bytes()).hexdigest() for f in kg.rglob('*.smali')}
subprocess.run([str(U/'out/tools/bin/apktool'),'b','-j','4',str(R/'services-current-smali'),'-o',str(R/'services-bt-stats-gated-built.jar')],check=True)
assert before=={str(f.relative_to(kg)):hashlib.sha256(f.read_bytes()).hexdigest() for f in kg.rglob('*.smali')}
source=R/'services-bt-gated.jar'
with zipfile.ZipFile(source) as orig,zipfile.ZipFile(R/'services-bt-stats-gated-built.jar') as rebuilt,zipfile.ZipFile(R/'services-bt-stats-gated.jar','w') as out:
 for info in orig.infolist():out.writestr(info,rebuilt.read(info.filename) if info.filename=='classes2.dex' else orig.read(info.filename))
 out.comment=orig.comment
with zipfile.ZipFile(source) as orig,zipfile.ZipFile(R/'services-bt-stats-gated.jar') as out:
 assert all(orig.read(n)==out.read(n) for n in orig.namelist() if n!='classes2.dex')
print('BATTERY_BT_CAPABILITY_GATED_SHA256='+hashlib.sha256((R/'services-bt-stats-gated.jar').read_bytes()).hexdigest())
