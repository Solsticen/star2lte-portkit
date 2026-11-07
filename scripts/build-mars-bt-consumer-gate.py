from pathlib import Path
import subprocess,zipfile,hashlib,json
K=Path('/home/mkla1111/s9-port-build/port-kit');R=K/'inspect/phonefarm-consistency';U=K/'workspace/un1ca'
p=R/'services-current-smali/smali/com/android/server/am/mars/filter/filter/BlueToothConnectedFilter.smali';s=p.read_text()
assert '.field public mBluetoothSupported:Z' not in s
s=s.replace('.field public mBluetoothAdapter:Landroid/bluetooth/BluetoothAdapter;', '.field public mBluetoothAdapter:Landroid/bluetooth/BluetoothAdapter;\n\n.field public mBluetoothSupported:Z')
old='.method public final init(Landroid/content/Context;)V\n    .locals 0\n\n    return-void\n.end method'
new='.method public final init(Landroid/content/Context;)V\n    .locals 1\n\n    invoke-virtual {p1}, Landroid/content/Context;->getPackageManager()Landroid/content/pm/PackageManager;\n    move-result-object p1\n    const-string v0, "android.hardware.bluetooth"\n    invoke-virtual {p1, v0}, Landroid/content/pm/PackageManager;->hasSystemFeature(Ljava/lang/String;)Z\n    move-result p1\n    iput-boolean p1, p0, Lcom/android/server/am/mars/filter/filter/BlueToothConnectedFilter;->mBluetoothSupported:Z\n    return-void\n.end method'
assert s.count(old)==1;s=s.replace(old,new)
needle='    :cond_0\n    iget-object v0, p0, Lcom/android/server/am/mars/filter/filter/BlueToothConnectedFilter;->mBluetoothAdapter:Landroid/bluetooth/BluetoothAdapter;'
gate='    :cond_0\n    iget-boolean v0, p0, Lcom/android/server/am/mars/filter/filter/BlueToothConnectedFilter;->mBluetoothSupported:Z\n    if-nez v0, :portkit_bt_supported\n    return-void\n\n    :portkit_bt_supported\n    iget-object v0, p0, Lcom/android/server/am/mars/filter/filter/BlueToothConnectedFilter;->mBluetoothAdapter:Landroid/bluetooth/BluetoothAdapter;'
assert s.count(needle)==1;s=s.replace(needle,gate);p.write_text(s)
subprocess.run([str(U/'out/tools/bin/apktool'),'b','-j','4',str(R/'services-current-smali'),'-o',str(R/'services-bt-gated-built.jar')],check=True)
source=R/'services-sat-gated.jar';assert hashlib.sha256(source.read_bytes()).hexdigest()=='6fe303fdf368cbb9a1f307863c037338da5a7ee12bc4a31b4905cba1116aa6e4'
with zipfile.ZipFile(source) as orig,zipfile.ZipFile(R/'services-bt-gated-built.jar') as rebuilt,zipfile.ZipFile(R/'services-bt-gated.jar','w') as out:
 for info in orig.infolist():out.writestr(info,rebuilt.read(info.filename) if info.filename=='classes.dex' else orig.read(info.filename))
 out.comment=orig.comment
with zipfile.ZipFile(source) as orig,zipfile.ZipFile(R/'services-bt-gated.jar') as out:
 assert all(orig.read(n)==out.read(n) for n in orig.namelist() if n!='classes.dex')
print('MARs_BT_CONSUMER_FEATURE_GATED_SHA256='+hashlib.sha256((R/'services-bt-gated.jar').read_bytes()).hexdigest())
