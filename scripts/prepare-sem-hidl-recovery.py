"""Prepare recovery installer with guarded two-file rollback, and build overlay."""
import hashlib
import json
from pathlib import Path

root = Path('outputs/debug-20261006/metadata-sem')
manifest = json.loads((root / 'sem-stage-manifest.json').read_text(encoding='utf-8-sig'))
names = ['libsec_semAidl.so', 'vendor.samsung.hardware.security.sem@1.0.so']
hashes = {name: manifest['staged'][name]['sha256'] for name in names}
before = manifest['frontend_baseline_sha256']
assert hashlib.sha256((root / 'libsec_semAidl.before.so').read_bytes()).hexdigest() == before
for name in names:
    assert hashlib.sha256((root / 'sem-payload' / name).read_bytes()).hexdigest() == hashes[name]
common = '''#!/sbin/sh
set -eu
[ -x /sbin/twrp ]
[ "$(getprop ro.boot.em.model)" = SM-G965F ]
mountpoint -q /system_root
BASE=/system_root/system/lib64
SAVE=/cache/portkit-sem-hidl-before
SRC=/data/local/tmp/portkit-sem-hidl
FRONT=$BASE/libsec_semAidl.so
PROXY=$BASE/vendor.samsung.hardware.security.sem@1.0.so
sha() { sha256sum "$1" | cut -d ' ' -f 1; }
put() {
 cp "$1" "$2.portkit-sem-next" || return 1
 chown 0:0 "$2.portkit-sem-next" || return 1
 chmod 0644 "$2.portkit-sem-next" || return 1
 chcon u:object_r:system_lib_file:s0 "$2.portkit-sem-next" || true
 ls -lZ "$2.portkit-sem-next" | grep -q '[[:space:]]u:object_r:system_lib_file:s0[[:space:]]' || return 1
 [ "$(sha "$1")" = "$(sha "$2.portkit-sem-next")" ] || return 1
 mv "$2.portkit-sem-next" "$2" || return 1
}
'''
install = common + f'''
[ "$(sha "$FRONT")" = {before} ]
[ ! -e "$PROXY" ] && [ ! -L "$PROXY" ]
[ "$(sha "$SRC/{names[0]}")" = {hashes[names[0]]} ]
[ "$(sha "$SRC/{names[1]}")" = {hashes[names[1]]} ]
if [ "${{1:-}}" = --check ]; then echo SEM_HIDL_PRECHECK_PASS; exit 0; fi
mkdir -p "$SAVE"
chmod 0700 "$SAVE"
[ -e "$SAVE/libsec_semAidl.so" ] || cp "$FRONT" "$SAVE/libsec_semAidl.so"
[ "$(sha "$SAVE/libsec_semAidl.so")" = {before} ]
done_ok=0
finish() {{
 result=$?
 trap - EXIT
 set +e
 if [ "$done_ok" != 1 ]; then
  put "$SAVE/libsec_semAidl.so" "$FRONT" || result=1
  if [ -e "$PROXY" ]; then
   if [ "$(sha "$PROXY")" = {hashes[names[1]]} ]; then rm "$PROXY" || result=1; else result=1; fi
  fi
 fi
 sync
 mount -o remount,ro /system_root || result=1
 exit "$result"
}}
mount -o remount,rw /system_root
trap finish EXIT
put "$SRC/{names[1]}" "$PROXY"
put "$SRC/{names[0]}" "$FRONT"
[ "$(sha "$FRONT")" = {hashes[names[0]]} ]
[ "$(sha "$PROXY")" = {hashes[names[1]]} ]
done_ok=1
echo SEM_HIDL_FRONTEND_INSTALLED_RUNTIME_PENDING
'''
rollback = common + f'''
[ "$(sha "$SAVE/libsec_semAidl.so")" = {before} ]
case "$(sha "$FRONT")" in {before}|{hashes[names[0]]}) ;; *) exit 1 ;; esac
if [ -e "$PROXY" ]; then [ "$(sha "$PROXY")" = {hashes[names[1]]} ]; fi
mount -o remount,rw /system_root
trap 'sync; mount -o remount,ro /system_root' EXIT
put "$SAVE/libsec_semAidl.so" "$FRONT"
if [ -e "$PROXY" ]; then rm "$PROXY"; fi
[ "$(sha "$FRONT")" = {before} ]
echo SEM_HIDL_CODE_ROLLBACK_COMPLETE
'''
for name, text in [('recovery-install-sem-hidl.sh', install), ('recovery-rollback-sem-hidl.sh', rollback)]:
    Path('port-kit/scripts', name).write_text(text, encoding='utf-8', newline='\n')
mod = Path('port-kit/overlay/unica/mods') / ('z'*22 + '_sem_hidl_frontend')
(mod / 'payload').mkdir(parents=True, exist_ok=True)
for name in names:
    (mod / 'payload' / name).write_bytes((root / 'sem-payload' / name).read_bytes())
customize = f'''SKIPUNZIP=1
[ "$TARGET_CODENAME" = star2lte ] || return 0
[ "${{PORTKIT_TRUST_PROFILE:-false}}" = true ] || return 0
type _EXYNOS9810_FINAL_SET_METADATA >/dev/null 2>&1 || return 1
case "$(sha256sum "$WORK_DIR/system/system/lib64/libsec_semAidl.so" | cut -d ' ' -f 1)" in {before}|{hashes[names[0]]}) ;; *) return 1 ;; esac
'''
for name in names:
    customize += f'''[ "$(sha256sum "$MODPATH/payload/{name}" | cut -d ' ' -f 1)" = {hashes[name]} ] || return 1
cp "$MODPATH/payload/{name}" "$WORK_DIR/system/system/lib64/{name}" || return 1
_EXYNOS9810_FINAL_SET_METADATA system system/system/lib64/{name} 0 0 644 u:object_r:system_lib_file:s0 || return 1
'''
customize += "LOG '- Routed existing SEM C ABI through original HIDL1.0 frontend; native backend statuses preserved'\n"
(mod / 'customize.sh').write_text(customize, encoding='utf-8', newline='\n')
(mod / 'README.md').write_text('''S9+ SEM transport fix: original S10 libsec_semHal.so bytes installed at libsec_semAidl.so dependency filename, original S9+ HIDL1.0 interface proxy copied to system namespace. C entrypoint ABI verified, strong ELF closure verified; runtime validation required before accepting this candidate. JNI/framework/TA/vendor backend/ACLs/command bodies and returned statuses unchanged. No fake AIDL service or successful attestation. No secure-state reset.\n''')
manifest['status'] = 'PREPARED_RECOVERY_TRIAL_RUNTIME_PENDING'
manifest['rollback_phone'] = '/cache/portkit-sem-hidl-before/libsec_semAidl.so'
(root / 'sem-progress.json').write_text(json.dumps(manifest, indent=2))
print('SEM_RECOVERY_AND_BUILD_OVERLAY_PREPARED')
