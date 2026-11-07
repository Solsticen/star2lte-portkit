"""Prepare default-only boot helper and exact two-file recovery rollback."""
import hashlib
import json
from pathlib import Path
out = Path('outputs/debug-20261006/autoblocker-default')
mod = Path('port-kit/overlay/unica/mods') / ('z'*23 + '_autoblocker_default_off')
payload = mod / 'payload'
source_files = {
    'autoblocker-default-off.sh': payload / 'autoblocker-default-off.sh',
    'portkit-autoblocker-defaults.rc': payload / 'portkit-autoblocker-defaults.rc',
}
targets = {
    'autoblocker-default-off.sh': '/system_root/system/etc/portkit/autoblocker-default-off.sh',
    'portkit-autoblocker-defaults.rc': '/system_root/system/etc/init/portkit-autoblocker-defaults.rc',
}
hashes = {name: hashlib.sha256(path.read_bytes()).hexdigest() for name, path in source_files.items()}
common = '''#!/sbin/sh
set -eu
[ -x /sbin/twrp ]
[ "$(getprop ro.boot.em.model)" = SM-G965F ]
mountpoint -q /system_root
SRC=/data/local/tmp/portkit-autoblocker-default
sha() { sha256sum "$1" | cut -d ' ' -f 1; }
put() {
 cp "$1" "$2.portkit-ab-next" || return 1
 chown 0:0 "$2.portkit-ab-next" || return 1
 chmod 0644 "$2.portkit-ab-next" || return 1
 chcon u:object_r:system_file:s0 "$2.portkit-ab-next" || true
 ls -lZ "$2.portkit-ab-next" | grep -q '[[:space:]]u:object_r:system_file:s0[[:space:]]' || return 1
 [ "$(sha "$1")" = "$(sha "$2.portkit-ab-next")" ] || return 1
 mv "$2.portkit-ab-next" "$2" || return 1
}
'''
precheck = ''
remove = ''
for name, target in targets.items():
    precheck += f'[ ! -e "{target}" ] && [ ! -L "{target}" ]\n[ "$(sha "$SRC/{name}")" = {hashes[name]} ]\n'
    remove += f'if [ -e "{target}" ]; then [ "$(sha "{target}")" = {hashes[name]} ] && rm "{target}" || return 1; fi\n'
install = common + precheck + '''if [ "${1:-}" = --check ]; then echo AUTOBLOCKER_DEFAULT_PRECHECK_PASS; exit 0; fi
remove_trial() {
''' + remove + '''}
done_ok=0
finish() {
 result=$?
 trap - EXIT
 set +e
 if [ "$done_ok" != 1 ]; then remove_trial || result=1; fi
 sync
 mount -o remount,ro /system_root || result=1
 exit "$result"
}
mount -o remount,rw /system_root
trap finish EXIT
mkdir -p /system_root/system/etc/portkit
chown 0:0 /system_root/system/etc/portkit
chmod 0755 /system_root/system/etc/portkit
chcon u:object_r:system_file:s0 /system_root/system/etc/portkit || true
'''
for name, target in targets.items():
    install += f'put "$SRC/{name}" "{target}"\n[ "$(sha "{target}")" = {hashes[name]} ]\n'
install += 'done_ok=1\necho AUTOBLOCKER_DEFAULT_INSTALLED\n'
rollback = common + '''remove_trial() {
''' + remove + '''}
mount -o remount,rw /system_root
trap 'sync; mount -o remount,ro /system_root' EXIT
remove_trial
echo AUTOBLOCKER_DEFAULT_CODE_ROLLBACK_COMPLETE
'''
for filename, data in [('recovery-install-autoblocker-default.sh', install), ('recovery-rollback-autoblocker-default.sh', rollback)]:
    Path('port-kit/scripts', filename).write_text(data, encoding='utf-8', newline='\n')
custom = '''SKIPUNZIP=1
[ "$TARGET_CODENAME" = star2lte ] || return 0
[ "${PORTKIT_TRUST_PROFILE:-false}" = true ] || return 0
type _EXYNOS9810_FINAL_SET_METADATA >/dev/null 2>&1 || return 1
mkdir -p "$WORK_DIR/system/system/etc/portkit" || return 1
_EXYNOS9810_FINAL_SET_METADATA system system/system/etc/portkit 0 0 755 u:object_r:system_file:s0 || return 1
'''
for name, target in targets.items():
    relative = target.replace('/system_root/', 'system/')
    custom += f'''[ "$(sha256sum "$MODPATH/payload/{name}" | cut -d ' ' -f 1)" = {hashes[name]} ] || return 1
if [ -e "$WORK_DIR/{relative}" ]; then
 [ "$(sha256sum "$WORK_DIR/{relative}" | cut -d ' ' -f 1)" = {hashes[name]} ] || return 1
fi
cp "$MODPATH/payload/{name}" "$WORK_DIR/{relative}" || return 1
_EXYNOS9810_FINAL_SET_METADATA system {relative} 0 0 644 u:object_r:system_file:s0 || return 1
'''
custom += "LOG '- Auto Blocker SetupWizard default OFF; existing selections preserved'\n"
(mod/'customize.sh').write_text(custom, encoding='utf-8', newline='\n')
(out/'manifest.json').write_text(json.dumps({'status':'PREPARED', 'files':hashes, 'targets':targets,
    'scope':'Seed only missing System rampart_suw_main_on=0; no protected Secure setting/ADB/security-engine rewrite; original APK signatures preserved'}, indent=2))
print(json.dumps({'files':hashes,'module':str(mod)},indent=2))
