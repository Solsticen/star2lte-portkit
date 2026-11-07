import hashlib
import importlib.util
import json
import subprocess
import zipfile
from pathlib import Path
K=Path('/home/mkla1111/s9-port-build/port-kit');U=K/'workspace/un1ca';R=K/'workspace/fresh-g965n';P=R/'nfc-off-payload';O=R/'out'
record=json.loads((P/'nfc-off-manifest.json').read_text())
assert record['user_authorized'] and record['framework_retained'] and not record['backend_declared']
def target(path):
    if path.startswith('system/'):return '/system_root/'+path[len('system/'):]
    if path.startswith('vendor/'):return '/vendor/'+path[len('vendor/'):]
    if path.startswith('odm/'):return '/odm/'+path[len('odm/'):]
    raise ValueError(path)
lines=['#!/sbin/sh','set -eu','[ "$(getprop ro.boot.em.model)" = SM-G965N ]','[ "$(getprop ro.bootloader)" = G965NKSU5FVG2 ]',
       'B=/dev/block/platform/11120000.ufs/by-name',
       'mkdir -p /system_root /vendor',
       'mountpoint -q /system_root || mount -t ext4 -o ro "$B/SYSTEM" /system_root',
       'mountpoint -q /vendor || mount -t ext4 -o ro "$B/VENDOR" /vendor',
       'sha() { sha256sum "$1" | cut -d " " -f 1; }']
for change in record['changes']:
    if 'removed_directory' in change:
        path=target(change['removed_directory']);apk=path+'/'+Path(path).name+'.apk'
        lines.append(f'if [ -d "{path}" ]; then [ ! -L "{path}" ]; [ "$(sha "{apk}")" = "{change["apk_sha256"]}" ]; fi')
    else:
        path=target(change['path']);payload=P/change['payload']
        assert hashlib.sha256(payload.read_bytes()).hexdigest()==change['after']
        lines.append(f'got="$(sha "{path}")"; [ "$got" = "{change["before"]}" ] || [ "$got" = "{change["after"]}" ]')
        lines.append(f'[ "$(sha /tmp/portkit-nfc-off/{change["payload"]})" = "{change["after"]}" ]')
lines.extend(['mount -o remount,rw /system_root','mount -o remount,rw /vendor',
              "trap 'sync; mount -o remount,ro /system_root; mount -o remount,ro /vendor' EXIT"])
for change in record['changes']:
    if 'removed_directory' in change:
        path=target(change['removed_directory'])
        assert path in ('/system_root/system/priv-app/NfcNci','/system_root/system/priv-app/SecNfc')
        lines.append(f'rm -rf "{path}"; [ ! -e "{path}" ]')
    else:
        path=target(change['path'])
        lines.append(f'cat /tmp/portkit-nfc-off/{change["payload"]} >"{path}"')
        lines.append(f'[ "$(sha "{path}")" = "{change["after"]}" ]')
lines.extend(['echo NFC_UNSUPPORTED_DEFAULTS_INSTALLED_DATA_UNTOUCHED','sync'])
(P/'install.sh').write_text('\n'.join(lines)+'\n')
edify='''ui_print("G965N phonefarm: NFC unsupported by design; userdata preserved.");
assert(getprop("ro.boot.em.model") == "SM-G965N");
assert(package_extract_dir("nfc-off", "/tmp/portkit-nfc-off"));
assert(run_program("/sbin/sh", "/tmp/portkit-nfc-off/install.sh") == 0);
ui_print("NFC consumers/features/HAL gated. Reboot Android.");
'''
unsigned=O/'PortKit_G965N_NFC-unsupported-data-preserving-unsigned.zip';signed=O/'PortKit_G965N_NFC-unsupported-data-preserving-sign.zip'
with zipfile.ZipFile(unsigned,'w',compression=zipfile.ZIP_STORED) as z:
    z.write(K/'assets/installer/updater-star2lte-compatible','META-INF/com/google/android/update-binary')
    z.writestr('META-INF/com/google/android/updater-script',edify)
    for path in P.iterdir():z.write(path,'nfc-off/'+path.name)
subprocess.run([str(U/'out/tools/bin/signapk'),'-w',str(K/'private/ota/portkit_ota.x509.pem'),str(K/'private/ota/portkit_ota.pk8'),str(unsigned),str(signed)],check=True)
spec=importlib.util.spec_from_file_location('portkit',K/'tools/portkit.py');module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module)
with zipfile.ZipFile(signed) as z:
    assert z.testzip() is None;module.verify_zip_signature(signed,z.namelist(),z)
digest=hashlib.sha256(signed.read_bytes()).hexdigest()
(O/(signed.name+'.sha256')).write_text(digest+'  '+signed.name+'\n')
print('SIGNED_NFC_OFF_UPDATE_VERIFIED',signed.stat().st_size,digest,flush=True)
