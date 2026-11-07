#!/usr/bin/env python3
"""Build a disposable ordinary-app attestation probe offline; no phone access."""
from pathlib import Path
import hashlib
import json
import re
import subprocess
import zipfile

K = Path('/home/mkla1111/s9-port-build/port-kit')
U = K / 'workspace/un1ca'
R = K / 'inspect/phonefarm-consistency'
A = K / 'inspect/integrity-repair-20261009/app-attestation-probe'
A.mkdir(parents=True, exist_ok=True)
for directory in ('classes', 'dex'):
    (A / directory).mkdir(exist_ok=True)
manifest = '''<manifest xmlns:android="http://schemas.android.com/apk/res/android"
 package="com.portkit.attestationprobe" android:versionCode="1" android:versionName="1">
 <uses-sdk android:minSdkVersion="31" android:targetSdkVersion="35"/>
 <application android:hasCode="true" android:debuggable="true" android:allowBackup="false"
  android:label="PortKit disposable attestation probe">
  <activity android:name=".AttestationProbeActivity" android:exported="true"
   android:excludeFromRecents="true" android:theme="@android:style/Theme.Material.Light.NoActionBar"/>
 </application>
</manifest>
'''
source = (K / 'scripts/AttestationProbeActivity.java').read_text()
(A / 'AndroidManifest.xml').write_text(manifest)
(A / 'AttestationProbeActivity.java').write_text(source)
subprocess.run(['javac', '-source', '8', '-target', '8', '-cp', str(R / 'android-36.jar'),
                '-d', str(A / 'classes'), str(A / 'AttestationProbeActivity.java')], check=True)
classes = [str(path) for path in (A / 'classes').rglob('*.class')]
subprocess.run(['java', '-cp', str(K / 'inspect/keystore-probe/r8-8.3.37.jar'),
                'com.android.tools.r8.D8', '--min-api', '31', '--lib', str(R / 'android-36.jar'),
                '--output', str(A / 'dex')] + classes, check=True)
aapt = U / 'external/apktool/brut.apktool/apktool-lib/build/resources/main/prebuilt/linux/aapt2'
subprocess.run([str(aapt), 'link', '-o', str(A / 'unsigned.apk'), '--manifest',
                str(A / 'AndroidManifest.xml'), '-I', str(R / 'android-36.jar')], check=True)
with zipfile.ZipFile(A / 'unsigned.apk', 'a', compression=zipfile.ZIP_DEFLATED) as archive:
    archive.write(A / 'dex/classes.dex', 'classes.dex')
classpath = (K / 'workspace/apksig-helper/apksig-classpath.txt').read_text().strip()
apk = A / 'attestation-app-probe.apk'
subprocess.run(['java', '-cp', classpath + ':' + str(K / 'workspace/apksig-helper'),
                'SignDiagnosticOverlay', str(A / 'unsigned.apk'), str(apk),
                str(U / 'security/aosp_testkey.pk8'), str(U / 'security/aosp_testkey.x509.pem')], check=True)
certificate = subprocess.check_output(['java', '-cp', classpath + ':' + str(K / 'workspace/apksig-helper'),
                                      'ApkSignerDigest', str(apk)], text=True)
certificate_digests = re.findall(r'\b[0-9a-f]{64}\b', certificate)
assert len(certificate_digests) == 1, certificate
(A / 'apk-signature-verification.txt').write_text(certificate)
permissions = subprocess.check_output([str(aapt), 'dump', 'permissions', str(apk)], text=True)
assert 'uses-permission:' not in permissions, permissions
(A / 'apk-permissions.txt').write_text(permissions)
receipt = {
    'apk': str(apk), 'bytes': apk.stat().st_size,
    'sha256': hashlib.sha256(apk.read_bytes()).hexdigest(),
    'package': 'com.portkit.attestationprobe',
    'activity': 'com.portkit.attestationprobe/.AttestationProbeActivity',
    'permissions': [], 'shared_uid': False, 'privileged_installation': False,
    'algorithms': ['EC P-256/SHA256withECDSA', 'RSA2048/SHA256withRSA PKCS1'],
    'challenge_bytes_per_test': 32,
    'private_key_export': False, 'key_import': False, 'device_id_attestation': False,
    'strongbox_request': False, 'network_requests': False,
    'alias_scope': 'fresh random UUID, collision checked; deletes only own reserved name',
    'watchdog_ms': 90000,
    'timeout_semantics': 'TIMEOUT_PENDING_CLEANUP; no repeated request, no claim Binder was interrupted',
    'signature_verification': 'PASS', 'manifest_permission_audit': 'PASS',
    'apk_signer_certificate_sha256': certificate_digests[0],
    'installed_on_device': False,
    'source_sha256': hashlib.sha256(source.encode()).hexdigest(),
    'manifest_sha256': hashlib.sha256(manifest.encode()).hexdigest(),
    'limits': 'Crypto_PASS_CHAIN_AUDIT_PENDING is not Google Play acceptance or an Integrity verdict',
}
(A / 'build-lock.json').write_text(json.dumps(receipt, indent=2) + '\n')
print(json.dumps(receipt, indent=2))
