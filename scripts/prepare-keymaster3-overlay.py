from pathlib import Path
import hashlib
import json
import tarfile

base = Path(__file__).resolve().parents[2]
manifest = json.loads((base / 'outputs/debug-20261004/keymaster3-restore-manifest.json').read_text())
mod = base / 'port-kit/overlay/unica/mods/zzzzzzzzzzzz_keymaster3'
mod.mkdir(exist_ok=True)
runpath_records = json.loads((base / 'outputs/debug-20261004/keymaster3-runpath-manifest.json').read_text())
with tarfile.open(base / 'outputs/debug-20261004/keymaster3-runpath.tar') as archive:
    for rel, record in runpath_records.items():
        assert rel in manifest['files'] and record['before_sha256'] == manifest['files'][rel]['sha256']
        raw = archive.extractfile(rel).read()
        assert hashlib.sha256(raw).hexdigest() == record['sha256']
        dest = mod / 'runpath-elfs' / rel
        dest.parent.mkdir(parents=True, exist_ok=True)
        dest.write_bytes(raw)
rc = '''service vendor.keymaster-3-0 /vendor/bin/hw/android.hardware.keymaster@3.0-service
    interface android.hardware.keymaster@3.0::IKeymasterDevice default
    class early_hal
    user system
    group system drmrpc
'''
(mod / 'android.hardware.keymaster@3.0-service.rc').write_bytes(rc.encode())
rows = []
for rel, record in manifest['files'].items():
    if rel.startswith('etc/'):
        continue
    source = record['source'].split('/workspace/un1ca/', 1)[1]
    rows.append('    ' + rel + '|' + source + '|' + record['sha256'] + ' \\')
listing = '\n'.join(rows).rstrip(' \\')
script = '''SKIPUNZIP=1
[ "$TARGET_CODENAME" = star2lte ] || return 0
[ "${PORTKIT_TRUST_PROFILE:-false}" = true ] || return 0
type _EXYNOS9810_FINAL_SET_METADATA >/dev/null 2>&1 || return 1
# Keep KM3 libraries private so the legacy implementation cannot replace
# dependencies used by the separate KM4 software service.
for KM3_ROW in \\
''' + listing + '''; do
    IFS='|' read -r KM3_DEST KM3_SOURCE KM3_HASH <<< "$KM3_ROW"
    [ "$(sha256sum "$SRC_DIR/$KM3_SOURCE" | cut -d ' ' -f 1)" = "$KM3_HASH" ] || return 1
    mkdir -p "$(dirname "$WORK_DIR/vendor/$KM3_DEST")" || return 1
    cp -f "$SRC_DIR/$KM3_SOURCE" "$WORK_DIR/vendor/$KM3_DEST" || return 1
    case "$KM3_DEST" in
        bin/*) KM3_MODE=755; KM3_GROUP=2000; KM3_LABEL=hal_keymaster_default_exec ;;
        *) KM3_MODE=644; KM3_GROUP=0; KM3_LABEL=vendor_file ;;
    esac
    _EXYNOS9810_FINAL_SET_METADATA vendor "vendor/$KM3_DEST" 0 "$KM3_GROUP" "$KM3_MODE" "u:object_r:$KM3_LABEL:s0" || return 1
done
_EXYNOS9810_FINAL_SET_METADATA vendor vendor/lib64/keymaster3 0 0 755 u:object_r:vendor_file:s0 || return 1
KM3_RC=android.hardware.keymaster@3.0-service.rc
''' + f'''[ "$(sha256sum "$MODPATH/$KM3_RC" | cut -d ' ' -f 1)" = {hashlib.sha256(rc.encode()).hexdigest()} ] || return 1
''' + r'''cp -f "$MODPATH/$KM3_RC" "$WORK_DIR/vendor/etc/init/$KM3_RC" || return 1
_EXYNOS9810_FINAL_SET_METADATA vendor "vendor/etc/init/$KM3_RC" 0 0 644 u:object_r:vendor_configs_file:s0 || return 1
KM3_MANIFEST="$WORK_DIR/vendor/etc/vintf/manifest.xml"
[ -f "$KM3_MANIFEST" ] || return 1
KM3_BLOCK=$(sed -n '/<name>android.hardware.keymaster<\/name>/,/<\/hal>/p' "$KM3_MANIFEST")
grep -q '<version>4.0</version>' <<< "$KM3_BLOCK" || return 1
if ! grep -q '<version>3.0</version>' <<< "$KM3_BLOCK"; then
    sed -i '/<name>android.hardware.keymaster<\/name>/,/<\/hal>/ { /<version>4.0<\/version>/a\        <version>3.0</version>
    }' "$KM3_MANIFEST" || return 1
fi
if ! grep -q '@3.0::IKeymasterDevice/default' <<< "$KM3_BLOCK"; then
    sed -i '/<name>android.hardware.keymaster<\/name>/,/<\/hal>/ { /<fqname>@4.0::IKeymasterDevice\/default<\/fqname>/a\        <fqname>@3.0::IKeymasterDevice/default</fqname>
    }' "$KM3_MANIFEST" || return 1
fi
_EXYNOS9810_FINAL_SET_METADATA vendor vendor/etc/vintf/manifest.xml 0 0 644 u:object_r:vendor_configs_file:s0 || return 1
LOG '- Restored legacy KM3 service and manifest; runtime security level still requires validation'
unset KM3_ROW KM3_DEST KM3_SOURCE KM3_HASH KM3_MODE KM3_GROUP KM3_LABEL KM3_RC KM3_MANIFEST KM3_BLOCK
'''
# Rows need quotes because pipe is shell syntax, not a path separator.
script = script.replace('for KM3_ROW in \\\n' + listing, 'for KM3_ROW in \\\n' + '\n'.join("    '" + row.strip().removesuffix(' \\') + "'" + (' \\' if i < len(rows)-1 else '') for i, row in enumerate(rows)))
runpath_lines = ['# Pinned RUNPATH-only ELF edits keep dependencies in the KM3 private directory.']
for rel, record in runpath_records.items():
    runpath_lines.extend([
        f'[ "$(sha256sum "$WORK_DIR/vendor/{rel}" | cut -d \' \' -f 1)" = {record["before_sha256"]} ] || return 1',
        f'[ "$(sha256sum "$MODPATH/runpath-elfs/{rel}" | cut -d \' \' -f 1)" = {record["sha256"]} ] || return 1',
        f'cp -f "$MODPATH/runpath-elfs/{rel}" "$WORK_DIR/vendor/{rel}" || return 1',
    ])
script = script.replace('KM3_RC=android.hardware.keymaster@3.0-service.rc', '\n'.join(runpath_lines) + '\nKM3_RC=android.hardware.keymaster@3.0-service.rc')
(mod / 'customize.sh').write_bytes(script.encode())
print('Keymaster3 build overlay prepared')
