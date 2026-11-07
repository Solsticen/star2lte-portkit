from pathlib import Path
import subprocess,hashlib,json
K=Path('/home/mkla1111/s9-port-build/port-kit');U=K/'workspace/un1ca';O=K/'inspect/bluetooth-restore-20261008'
AVB=['python3',str(U/'out/tools/bin/avbtool')]
original=(O/'bt-apex_pubkey.original').read_bytes()
matches=[]
for key in [U/'security/avb/testkey_rsa4096.pem',U/'external/android-tools/vendor/avb/test/data/testkey_rsa4096.pem']:
 pub=O/'bt-key-check.avbpubkey'
 subprocess.run(AVB+['extract_public_key','--key',str(key),'--output',str(pub)],check=True)
 match=pub.read_bytes()==original
 print('AVB_PUBLIC_KEY_MATCH',key,match)
 if match:matches.append(str(key))
P=K/'workspace/custom-s947b-u14d-vrr0-20261007/tree/system/system/apex/com.android.bt.apex'
J=(K/'workspace/apksig-helper/apksig-classpath.txt').read_text().strip()
subprocess.run(['javac','-cp',J,'-d',str(O),str(K/'tools/ApkSignerDigest.java')],check=True)
r=subprocess.run(['java','-cp',J+':'+str(O),'ApkSignerDigest',str(P)],capture_output=True,text=True)
print('APEX_SIGNER',r.stdout,r.stderr)
certs={}
for name in ['aosp_testkey','aosp_platform']:
 der=subprocess.check_output(['openssl','x509','-in',str(U/'security'/(name+'.x509.pem')),'-outform','DER'])
 certs[name]=hashlib.sha256(der).hexdigest()
 print('BUILD_CERT',name,certs[name])
report={'avb_matching_build_keys':matches,'container_signer_result':r.stdout.strip(),'build_certificate_sha256':certs}
(O/'apex-key-audit.json').write_text(json.dumps(report,indent=2))
