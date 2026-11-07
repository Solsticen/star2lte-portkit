from pathlib import Path
import re, subprocess
k=Path('/home/mkla1111/s9-port-build/port-kit')
o=k/'inspect/bluetooth-restore-20261008'
s=o/'bluetooth-apk-storage/smali/com/android/bluetooth/btservice'
p=s/'bluetoothkeystore/BluetoothKeystoreService.smali'
lines=p.read_text().splitlines()
print('METHODS_AND_FIELDS')
for n,line in enumerate(lines):
    if line.startswith(('.field','.method')):print(n+1,line)
print('CONSTRUCTOR_AND_START')
for start,end in [(1,95),(159,310),(1370,1585),(1590,1655)]:
    for n in range(start-1,min(end,len(lines))):print(n+1,lines[n])
print('ADAPTER_KEYSTORE_START')
lines=(s/'AdapterService.smali').read_text().splitlines()
for n in range(15885,15980):print(n+1,lines[n])
print('VK_FALSE_PATH')
r=subprocess.run(['llvm-objdump','-d','--start-address=0x6909e0','--stop-address=0x690af0',str(o/'libbluetooth_jni-legacy-controller-v5.so')],capture_output=True,text=True,check=True)
print(r.stdout)
