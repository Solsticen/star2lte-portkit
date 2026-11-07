from pathlib import Path
import hashlib,subprocess
K=Path('/home/mkla1111/s9-port-build/port-kit'); U=K/'workspace/un1ca'; R=K/'inspect/phonefarm-consistency'
s=R/'systemui-smali/smali/com/android/keyguard/KeyguardUpdateMonitor.smali'
text=s.read_text(); begin=text.index('.method public isFaceClass3()Z'); end=text.index('.end method',begin)
body=text[begin:end]; old='    iget-object v0, p0, Lcom/android/keyguard/KeyguardUpdateMonitor;->mFaceManager:Landroid/hardware/face/FaceManager;'
assert body.count(old)==1
assert 'portkit_face_absent' not in body
new=old+'\n\n    # Unsupported Face has no framework manager: never call a missing consumer.\n    if-eqz v0, :cond_0'
s.write_text(text[:begin]+body.replace(old,new)+text[end:])
subprocess.run([str(U/'out/tools/bin/apktool'),'b','-j','4','-f',str(R/'systemui-smali'),'-o',str(R/'SystemUI-face-gated-unsigned.apk')],check=True)
J=(K/'workspace/apksig-helper/apksig-classpath.txt').read_text().strip()
subprocess.run(['java','-cp',J+':'+str(K/'workspace/apksig-helper'),'SignDiagnosticOverlay',str(R/'SystemUI-face-gated-unsigned.apk'),str(R/'SystemUI-face-gated.apk'),str(U/'security/aosp_platform.pk8'),str(U/'security/aosp_platform.x509.pem')],check=True)
subprocess.run(['java','-cp',J+':'+str(K/'workspace/apksig-helper'),'ApkSignerDigest',str(U/'out/target/star2lte/work_dir/system/system/system_ext/priv-app/SystemUI/SystemUI.apk'),str(R/'SystemUI-face-gated.apk')],check=True)
print('SYSTEMUI_SHA256='+hashlib.sha256((R/'SystemUI-face-gated.apk').read_bytes()).hexdigest())
