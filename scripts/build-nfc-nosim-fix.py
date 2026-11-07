import hashlib
import json
import subprocess
from pathlib import Path
K=Path('/home/mkla1111/s9-port-build/port-kit');U=K/'workspace/un1ca';R=K/'workspace/fresh-g965n/nfc-fix'
original=K/'workspace/fresh-g965n/input/SecNfc.before.apk'
assert hashlib.sha256(original.read_bytes()).hexdigest()=='0344d0feed29f5e19bc9ed3a48642629e7b93f953cb2b156b439d214ed3046cd'
J=(K/'workspace/apksig-helper/apksig-classpath.txt').read_text().strip()+':'+str(K/'workspace/apksig-helper')
verified=subprocess.run(['java','-cp',J,'ApkSignerDigest',str(original)],capture_output=True,text=True,check=True).stdout
der=subprocess.run(['openssl','x509','-in',str(U/'security/aosp_platform.x509.pem'),'-outform','DER'],capture_output=True,check=True).stdout
certificate=hashlib.sha256(der).hexdigest()
print('ORIGINAL_SIGNATURE',verified.strip(),'PLATFORM_CERT',certificate,flush=True)
assert certificate in verified and '\ttrue\t' in verified, 'Do not change NFC signing identity'
path=R/'sec-decode/smali/com/samsung/android/nfc/cardemulation/CountryCodeService.smali'
text=path.read_text();start=text.index('.method private synthetic lambda$pickCountryCode$3()Ljava/lang/String;');end=text.index('.end method',start)
body=text[start:end]
old='    iget-object p0, p0, Lcom/samsung/android/nfc/cardemulation/CountryCodeService$TelephonyCountryCodeSlotInfo;->gsmOperatorCountryIso:Ljava/lang/String;'
assert body.count(old)==1 and ':portkit_no_slot' not in body
new='''    # No modem means no slot object. Feed absent country into the ORIGINAL
    # OEM Optional fallback; do not invent a SIM or operator country.
    if-eqz p0, :portkit_no_slot
'''+old+'''
    goto :portkit_country_value
    :portkit_no_slot
    const/4 p0, 0x0
    :portkit_country_value'''
path.write_text(text[:start]+body.replace(old,new)+text[end:])
unsigned=R/'SecNfc-nosim-unsigned.apk';signed=R/'SecNfc-nosim.apk'
subprocess.run([str(U/'out/tools/bin/apktool'),'b','-j','4','-f',str(R/'sec-decode'),'-o',str(unsigned)],check=True)
subprocess.run(['java','-cp',J,'SignDiagnosticOverlay',str(unsigned),str(signed),str(U/'security/aosp_platform.pk8'),str(U/'security/aosp_platform.x509.pem')],check=True)
after=subprocess.run(['java','-cp',J,'ApkSignerDigest',str(signed)],capture_output=True,text=True,check=True).stdout
assert certificate in after and '\ttrue\t' in after
record={'original_sha256':hashlib.sha256(original.read_bytes()).hexdigest(),'patched_sha256':hashlib.sha256(signed.read_bytes()).hexdigest(),
        'certificate_der_sha256':certificate,'signature_verification':'PASS','changed_method':'CountryCodeService.lambda$pickCountryCode$3',
        'semantics':'Absent slot produces absent GSM country and executes original OEM Optional fallback; no invented SIM/operator',
        'fresh_boot_test':'PENDING'}
(R/'nfc-nosim-fix.json').write_text(json.dumps(record,indent=2));print(json.dumps(record,indent=2),flush=True)
