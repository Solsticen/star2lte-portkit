"""Generate hash-pinned reversible recovery install; stock secure code unchanged."""
from pathlib import Path
import hashlib
import json

kit = Path('/home/mkla1111/s9-port-build/port-kit')
stage = kit / 'inspect/vaultkeeper1-candidate'
manifest = json.loads((stage / 'manifest.json').read_text())
files = manifest['files']
archive = kit / 'inspect/vaultkeeper1-candidate.tar'
archive_sha = hashlib.sha256(archive.read_bytes()).hexdigest()
def destination(rel):
    assert '..' not in rel.split('/')
    return '/system_root/' + rel if rel.startswith('system/') else '/' + rel

common = '''#!/sbin/sh
set -eu
[ -x /sbin/twrp ]
[ "$(getprop ro.product.device)" = star2lte ]
[ "$(getprop ro.boot.em.model)" = SM-G965F ]
mountpoint -q /system_root
mountpoint -q /vendor
SAVE=/cache/portkit-vaultkeeper1-hw-before
STAGE=/cache/portkit-vaultkeeper1-hw-candidate
'''
install = common + f'''[ ! -e "$SAVE" ]
[ ! -e "$STAGE" ]
[ "$(sha256sum /cache/portkit-vaultkeeper1-candidate.tar | cut -d ' ' -f 1)" = {archive_sha} ]
[ "$(sha256sum /system_root/system/lib64/libvkjni.so | cut -d ' ' -f 1)" = 05fd591d0bd737e32eb3de9f89abdf7d3e4bd05d8a2225ff5571da2da3a0d8b1 ]
[ ! -e /system_root/system/lib64/hw/vaultkeeper1 ]
[ ! -e /vendor/lib64/vaultkeeper1 ]
'''
for rel in files:
    if rel != 'system/lib64/libvkjni.so':
        install += f'[ ! -e "{destination(rel)}" ]\n'
install += '''mkdir "$STAGE"
tar xf /cache/portkit-vaultkeeper1-candidate.tar -C "$STAGE"
'''
for rel, info in files.items():
    install += f'[ "$(sha256sum "$STAGE/{rel}" | cut -d \' \' -f 1)" = {info["sha256"]} ]\n'
install += '''mkdir -p "$SAVE/system/lib64"
cp -p /system_root/system/lib64/libvkjni.so "$SAVE/system/lib64/libvkjni.so"
cp "$STAGE/manifest.json" "$SAVE/installed-manifest.json"
mount -o remount,rw /system_root
mount -o remount,rw /vendor
trap 'sync; mount -o remount,ro /system_root; mount -o remount,ro /vendor' EXIT
mkdir /system_root/system/lib64/hw/vaultkeeper1 /vendor/lib64/vaultkeeper1
chmod 0755 /system_root/system/lib64/hw/vaultkeeper1 /vendor/lib64/vaultkeeper1
chown 0:0 /system_root/system/lib64/hw/vaultkeeper1 /vendor/lib64/vaultkeeper1
chcon -v u:object_r:system_lib_file:s0 /system_root/system/lib64/hw/vaultkeeper1
chcon -v u:object_r:vendor_file:s0 /vendor/lib64/vaultkeeper1
'''
for rel, info in files.items():
    dst = destination(rel)
    install += (f'cp "$STAGE/{rel}" "{dst}"\nchown 0:0 "{dst}"\n'
                f'chmod {info["mode"]} "{dst}"\n'
                f'chcon -v {info["context"]} "{dst}"\n'
                f'[ "$(sha256sum "{dst}" | cut -d \' \' -f 1)" = {info["sha256"]} ]\n')
install += 'echo PORTKIT_VAULTKEEPER1_INSTALLED_FOR_LINKER_GATE\n'
(kit / 'scripts/recovery-install-vaultkeeper1.sh').write_text(install)

rollback = common + '''[ -f "$SAVE/system/lib64/libvkjni.so" ]
[ "$(sha256sum "$SAVE/system/lib64/libvkjni.so" | cut -d ' ' -f 1)" = 05fd591d0bd737e32eb3de9f89abdf7d3e4bd05d8a2225ff5571da2da3a0d8b1 ]
'''
for rel, info in files.items():
    rollback += f'[ "$(sha256sum "{destination(rel)}" | cut -d \' \' -f 1)" = {info["sha256"]} ]\n'
rollback += '''mount -o remount,rw /system_root
mount -o remount,rw /vendor
trap 'sync; mount -o remount,ro /system_root; mount -o remount,ro /vendor' EXIT
cp "$SAVE/system/lib64/libvkjni.so" /system_root/system/lib64/libvkjni.so
chmod 0644 /system_root/system/lib64/libvkjni.so
chown 0:0 /system_root/system/lib64/libvkjni.so
chcon -v u:object_r:system_lib_file:s0 /system_root/system/lib64/libvkjni.so
'''
for rel in files:
    if rel != 'system/lib64/libvkjni.so':
        rollback += f'rm "{destination(rel)}"\n'
rollback += '''rmdir /system_root/system/lib64/hw/vaultkeeper1 /vendor/lib64/vaultkeeper1
echo PORTKIT_VAULTKEEPER1_ROLLED_BACK
'''
(kit / 'scripts/recovery-rollback-vaultkeeper1.sh').write_text(rollback)
print('PINNED_INSTALL_AND_ROLLBACK_READY', archive_sha)
