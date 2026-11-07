"""Build an unsigned, one-method IMS frontend compatibility source artifact.

No phone access, ROM candidate creation, signing-key replacement or verifier
relaxation. The source APK/decoder remains immutable. The output is explicitly
not a flashable same-signer APK: original IMS signer has no matching local key.
"""
from pathlib import Path
import hashlib,json,os,re,shutil,subprocess,zipfile
K=Path('/home/mkla1111/s9-port-build/port-kit'); U=K/'workspace/un1ca'
R=K/'inspect/sim-restore-20261009'; S=R/'ims-donor-smali'; T=R/'ims-hidl-dispatch-trial'
APK=K/'workspace/custom-s947b-u14d-vrr0-bt6-1-20261009/tree/system/system/priv-app/imsservice/imsservice.apk'
APK_SHA='c47ac8bb59f0a20946bd58320af12b10f3c18582297a32706a6e8cc1d1126948'
ORIGINAL_CERT='34df0e7a9f1cf1892e45c056b4973cd81ccf148a4050d11aea4ac5a65f900a42'
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
assert sha(APK)==APK_SHA and S.is_dir() and not T.exists()
J=(K/'workspace/apksig-helper/apksig-classpath.txt').read_text().strip()+':'+str(K/'workspace/apksig-helper')
cert=subprocess.check_output(['java','-cp',J,'ApkSignerDigest',str(APK)],text=True)
assert '\ttrue\t'+ORIGINAL_CERT in cert
factory_rel='smali/com/sec/internal/ims/core/iil/IpcDispatcherFactory.smali'
old=(S/factory_rel).read_text()
assert old.count('.method public static getIpcDispatcher(I)Lcom/sec/internal/ims/core/iil/IpcDispatcher;')==1
assert '"ro.vendor.api_level"' in old and 'if-ge v0, v1, :cond_0' in old and 'const/16 v1, 0x21' in old
assert 'IpcDispatcherHidl;-><init>(I)V' in old and 'IpcDispatcherAidl;-><init>(I)V' in old
for p in ('smali/com/sec/internal/ims/core/iil/IpcDispatcherHidl.smali',
          'smali/com/sec/internal/ims/core/iil/ImsSecChannelCallback.smali',
          'smali/vendor/samsung/hardware/radio/channel/V2_0/ISehChannel.smali'):
 assert (S/p).is_file(), ('Real HIDL frontend definition missing',p)
hidl=(S/'smali/com/sec/internal/ims/core/iil/IpcDispatcherHidl.smali').read_text()
assert 'ISehChannel;->getService(Ljava/lang/String;)' in hidl and 'ISehChannel;->setCallback' in hidl and 'ISehChannel;->send(Ljava/util/ArrayList;)' in hidl
new_method='''.method public static getIpcDispatcher(I)Lcom/sec/internal/ims/core/iil/IpcDispatcher;
    .locals 3

    # VINTF capability selects the genuine transport. Vendor API alone does not
    # imply that a legacy device supplies stable Samsung radio-channel AIDL.
    sget-object v0, Lvendor/samsung/hardware/radio/channel/ISehRadioChannel;->DESCRIPTOR:Ljava/lang/String;
    new-instance v1, Ljava/lang/StringBuilder;
    invoke-direct {v1}, Ljava/lang/StringBuilder;-><init>()V
    invoke-virtual {v1, v0}, Ljava/lang/StringBuilder;->append(Ljava/lang/String;)Ljava/lang/StringBuilder;
    const-string v0, "/"
    invoke-virtual {v1, v0}, Ljava/lang/StringBuilder;->append(Ljava/lang/String;)Ljava/lang/StringBuilder;
    sget-object v0, Lcom/sec/internal/ims/core/iil/IpcDispatcher;->CHANNEL_SERVICE_NAME:[Ljava/lang/String;
    aget-object v0, v0, p0
    invoke-virtual {v1, v0}, Ljava/lang/StringBuilder;->append(Ljava/lang/String;)Ljava/lang/StringBuilder;
    invoke-virtual {v1}, Ljava/lang/StringBuilder;->toString()Ljava/lang/String;
    move-result-object v0
    invoke-static {v0}, Landroid/os/ServiceManager;->isDeclared(Ljava/lang/String;)Z
    move-result v0
    if-nez v0, :portkit_real_aidl

    new-instance v0, Lcom/sec/internal/ims/core/iil/IpcDispatcherHidl;
    invoke-direct {v0, p0}, Lcom/sec/internal/ims/core/iil/IpcDispatcherHidl;-><init>(I)V
    return-object v0

    :portkit_real_aidl
    new-instance v0, Lcom/sec/internal/ims/core/iil/IpcDispatcherAidl;
    invoke-direct {v0, p0}, Lcom/sec/internal/ims/core/iil/IpcDispatcherAidl;-><init>(I)V
    return-object v0
.end method'''
start=old.index('.method public static getIpcDispatcher('); end=old.index('.end method',start)+len('.end method')
new=old[:start]+new_method+old[end:]
T.mkdir(); shutil.copytree(S,T/'decode',symlinks=True)
(T/'IpcDispatcherFactory.before.smali').write_text(old)
(T/'IpcDispatcherFactory.after.smali').write_text(new)
(T/'decode'/factory_rel).write_text(new)
old_smali={str(p.relative_to(S)):sha(p) for p in S.rglob('*.smali')}
new_smali={str(p.relative_to(T/'decode')):sha(p) for p in (T/'decode').rglob('*.smali')}
changed=[p for p in old_smali if old_smali[p]!=new_smali.get(p)]
assert set(old_smali)==set(new_smali) and changed==[factory_rel], changed
unsigned=T/'imsservice-hidl-dispatch-UNSIGNED-NOT-FLASHABLE.apk'
subprocess.run(['java','-jar',str(U/'out/tools/bin/apktool.jar'),'b','-j','4',str(T/'decode'),'-o',str(unsigned)],check=True)
with zipfile.ZipFile(APK) as z,zipfile.ZipFile(unsigned) as n:
 assert z.read('classes.dex')!=n.read('classes.dex')
 for name in ('AndroidManifest.xml','resources.arsc'):
  assert z.read(name)==n.read(name), ('Untouched binary APK resource changed',name)
 old_files={s:z.read(s) for s in z.namelist() if not s.startswith('META-INF/')}
 new_files={s:n.read(s) for s in n.namelist() if not s.startswith('META-INF/')}
 assert set(old_files)==set(new_files)
 assert [s for s in old_files if old_files[s]!=new_files[s]]==['classes.dex']
 (T/'classes-compat.dex').write_bytes(n.read('classes.dex'))
assert sha(APK)==APK_SHA and (S/factory_rel).read_text()==old
record=dict(status='UNSIGNED_OFFLINE_SOURCE_ARTIFACT_NOT_INSTALLED',original_apk_sha256=APK_SHA,
 original_apk_certificate_der_sha256=ORIGINAL_CERT,original_signature_verification='PASS',
 output_apk_sha256=sha(unsigned),output_apk_certificate='UNSIGNED',output_signature_verification='NOT_SIGNED_NOT_FLASHABLE',
 changed_smali_files=changed,changed_apk_entries=['classes.dex'],binary_manifest_and_resources_unchanged=True,
 factory_before_sha256=sha(T/'IpcDispatcherFactory.before.smali'),factory_after_sha256=sha(T/'IpcDispatcherFactory.after.smali'),
 real_transport_choice='Stable AIDL declared for this actual slot -> AIDL; otherwise existing donor HIDL frontend',
 kernel_vendor_api_properties_unchanged=True,native_jni_backend_apk_identity_unchanged_as_source_inputs=True,
 source_snapshot_modified=False,original_signed_apk_modified=False,phone_access=False,rom_candidate_created=False,
 signed_trial_blocker='No local key matches original IMS/platform signer; do not reuse old signature block or claim same signer',
 runtime_acceptance='NOT_RUN')
(T/'build-lock.json').write_text(json.dumps(record,indent=2)+'\n')
print(json.dumps(record,indent=2))
