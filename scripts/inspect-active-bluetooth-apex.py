from pathlib import Path
import subprocess,zipfile,hashlib,json
K=Path('/home/mkla1111/s9-port-build/port-kit');U=K/'workspace/un1ca';O=K/'inspect/bluetooth-restore-20261008'
P=K/'workspace/custom-s947b-u14d-vrr0-20261007/tree/system/system/apex/com.android.bt.apex'
with zipfile.ZipFile(P) as z:
 print('APEX_ENTRIES',z.namelist())
 (O/'bt-apex_payload.img').write_bytes(z.read('apex_payload.img'))
 (O/'bt-apex_pubkey.original').write_bytes(z.read('apex_pubkey'))
 (O/'bt-apex_manifest.pb.original').write_bytes(z.read('apex_manifest.pb'))
 if 'apex_manifest.json' in z.namelist():print('MANIFEST',z.read('apex_manifest.json').decode())
L=O/'libbluetooth_jni-active-apex.so'
subprocess.run(['debugfs','-R',f'dump /lib64/libbluetooth_jni.so {L}',str(O/'bt-apex_payload.img')],check=True)
subprocess.run(['debugfs','-R','stat /lib64/libbluetooth_jni.so',str(O/'bt-apex_payload.img')],check=True)
subprocess.run(['python3',str(U/'out/tools/bin/avbtool'),'info_image','--image',str(O/'bt-apex_payload.img')],check=True)
b=L.read_bytes(); old=(K/'workspace/custom-s947b-u14d-vrr0-20261007/tree/system/system/lib64/libbluetooth_jni.so').read_bytes()
diff=[i for i,(x,y) in enumerate(zip(b,old)) if x!=y]
report={'apex_sha256':hashlib.sha256(P.read_bytes()).hexdigest(),'native_sha256':hashlib.sha256(b).hexdigest(),'size':len(b),'system_duplicate_size':len(old),'different_bytes':len(diff),'first_differing_offsets':diff[:100]}
(O/'active-apex-native-audit.json').write_text(json.dumps(report,indent=2));print(json.dumps(report,indent=2))
assert report['native_sha256']=='fe25f2682da9ea9933d5b3252e9323496255965f3e96471a025814db0c855d93'
