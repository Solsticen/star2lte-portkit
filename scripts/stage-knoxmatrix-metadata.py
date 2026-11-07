"""Prepare exact single-property cleanup and code-only recovery rollback."""
import hashlib
import json
from pathlib import Path

folder = Path('outputs/debug-20261006/metadata-sem')
original = (folder / 'system-build.prop.before').read_bytes()
assert original.count(b'ro.security.knoxmatrix=true') == 1
candidate = original.replace(b'ro.security.knoxmatrix=true', b'ro.security.knoxmatrix=false')
assert candidate.replace(b'ro.security.knoxmatrix=false', b'ro.security.knoxmatrix=true') == original
sha = lambda data: hashlib.sha256(data).hexdigest()
before, after = sha(original), sha(candidate)
(folder / 'system-build.prop.metadata').write_bytes(candidate)
common = '''#!/sbin/sh
set -eu
[ -x /sbin/twrp ]
[ "$(getprop ro.boot.em.model)" = SM-G965F ]
mountpoint -q /system_root
TARGET=/system_root/system/build.prop
SAVE=/cache/portkit-knoxmatrix-metadata-before
PAYLOAD=/data/local/tmp/portkit-knoxmatrix-metadata/system-build.prop
sha() { sha256sum "$1" | cut -d ' ' -f 1; }
put() {
 cp "$1" "$TARGET.portkit-km-next"
 chown 0:0 "$TARGET.portkit-km-next"
 chmod 0644 "$TARGET.portkit-km-next"
 chcon u:object_r:system_file:s0 "$TARGET.portkit-km-next" || true
 ls -lZ "$TARGET.portkit-km-next" | grep -q '[[:space:]]u:object_r:system_file:s0[[:space:]]'
 [ "$(sha "$1")" = "$(sha "$TARGET.portkit-km-next")" ]
 mv "$TARGET.portkit-km-next" "$TARGET"
}
'''
install = common + f'''
[ "$(sha "$TARGET")" = {before} ]
[ "$(sha "$PAYLOAD")" = {after} ]
if [ "${{1:-}}" = --check ]; then echo KNOXMATRIX_METADATA_PRECHECK_PASS; exit 0; fi
mkdir -p "$SAVE"
chmod 0700 "$SAVE"
[ -e "$SAVE/build.prop" ] || cp "$TARGET" "$SAVE/build.prop"
[ "$(sha "$SAVE/build.prop")" = {before} ]
done_ok=0
finish() {{
 result=$?
 trap - EXIT
 set +e
 if [ "$done_ok" != 1 ]; then put "$SAVE/build.prop" || result=1; fi
 sync
 mount -o remount,ro /system_root || result=1
 exit "$result"
}}
mount -o remount,rw /system_root
trap finish EXIT
put "$PAYLOAD"
[ "$(sha "$TARGET")" = {after} ]
done_ok=1
echo KNOXMATRIX_METADATA_INSTALLED
'''
rollback = common + f'''
[ "$(sha "$SAVE/build.prop")" = {before} ]
case "$(sha "$TARGET")" in {before}|{after}) ;; *) exit 1 ;; esac
mount -o remount,rw /system_root
trap 'sync; mount -o remount,ro /system_root' EXIT
put "$SAVE/build.prop"
[ "$(sha "$TARGET")" = {before} ]
echo KNOXMATRIX_METADATA_ROLLBACK_COMPLETE
'''
for name, text in [('recovery-install-knoxmatrix-metadata.sh', install), ('recovery-rollback-knoxmatrix-metadata.sh', rollback)]:
    Path('port-kit/scripts', name).write_text(text, encoding='utf-8', newline='\n')
mod = Path('port-kit/overlay/unica/mods') / ('z'*21 + '_knoxmatrix_metadata')
mod.mkdir(parents=True, exist_ok=True)
(mod / 'customize.sh').write_text('''SKIPUNZIP=1
[ "$TARGET_CODENAME" = star2lte ] || return 0
[ "${PORTKIT_TRUST_PROFILE:-false}" = true ] || return 0
type _EXYNOS9810_FINAL_SET_METADATA >/dev/null 2>&1 || return 1
python3 - "$WORK_DIR/system/system/build.prop" <<'PY' || return 1
from pathlib import Path
import re, sys
p = Path(sys.argv[1])
s = p.read_text()
s, n = re.subn(r'^ro\\.security\\.knoxmatrix=(?:true|false)$', 'ro.security.knoxmatrix=false', s, flags=re.M)
assert n == 1, 'Expected exactly one Knox Matrix capability property'
p.write_text(s)
PY
_EXYNOS9810_FINAL_SET_METADATA system system/system/build.prop 0 0 644 u:object_r:system_file:s0 || return 1
LOG '- Disabled unsupported donor Knox Matrix capability metadata on S9+'
''', encoding='utf-8', newline='\n')
report = {'baseline_sha256': before, 'candidate_sha256': after,
          'change': 'Only ro.security.knoxmatrix true -> false', 'status': 'PREPARED',
          'backup_phone': '/cache/portkit-knoxmatrix-metadata-before/build.prop'}
(folder / 'metadata-progress.json').write_text(json.dumps(report, indent=2))
print(json.dumps(report, indent=2))
