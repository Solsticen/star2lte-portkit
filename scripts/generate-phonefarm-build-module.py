"""Generate guarded final cleanup module from reviewed real-device payloads."""
from pathlib import Path
import hashlib, json, shutil

R=Path('outputs/debug-20261006/phonefarm-consistency')
M=Path('port-kit/overlay/unica/mods')/('z'*24+'_phonefarm_consistency')
(M/'payload').mkdir(parents=True,exist_ok=True)
manifest=json.loads((R/'cleanup-manifest.json').read_text())
known=json.loads((R/'build-allowed-baselines.json').read_text())
removed=json.loads((R/'build-remove-apks.json').read_text())
extra={'build_path':'system/system/priv-app/EasySetup/EasySetup.apk',
       'sha256':'702058e2c221fb639d591f45415010e053fa732c36246964ed67d335383035ff'}
if extra not in removed: removed.append(extra)
(R/'build-remove-apks.json').write_text(json.dumps(removed,indent=2))
script='''SKIPUNZIP=1
[ "$TARGET_CODENAME" = star2lte ] || return 0
[ "${PORTKIT_TRUST_PROFILE:-false}" = true ] || return 0
type _EXYNOS9810_FINAL_SET_METADATA >/dev/null 2>&1 || return 1
type _EXYNOS9810_SET_METADATA_SAFE >/dev/null 2>&1 || return 1
'''
install=''
for c in manifest['changes']:
    path=c['path']
    rel='system'+path if path.startswith(('/system/','/product/')) else path.lstrip('/')
    source=R/'payload'/c['payload']
    assert hashlib.sha256(source.read_bytes()).hexdigest()==c['after']
    shutil.copyfile(source,M/'payload'/c['payload'])
    allowed=list(dict.fromkeys(v for v in [c['before'],c['after']]+known.get(path,[]) if v))
    script+=f'[ "$(sha256sum "$MODPATH/payload/{c["payload"]}" | cut -d \' \' -f 1)" = {c["after"]} ] || return 1\n'
    script+=f'if [ -e "$WORK_DIR/{rel}" ]; then\n case "$(sha256sum "$WORK_DIR/{rel}" | cut -d \' \' -f 1)" in '+ '|'.join(allowed)+') ;; *) return 1 ;; esac\nfi\n'
    part='vendor' if path.startswith('/vendor/') else 'system'
    parent=Path(rel).parent.as_posix()
    parent_context='u:object_r:vendor_configs_file:s0' if part=='vendor' else 'u:object_r:system_file:s0'
    install+=f'mkdir -p "$WORK_DIR/{parent}" || return 1\n'
    install+=f'_EXYNOS9810_FINAL_SET_METADATA {part} {parent} 0 0 755 {parent_context} || return 1\n'
    install+=f'cp "$MODPATH/payload/{c["payload"]}" "$WORK_DIR/{rel}" || return 1\n'
    owner,group=c.get('owner','0:0').split(':')
    install+=f'_EXYNOS9810_FINAL_SET_METADATA {part} {rel} {owner} {group} 644 {c["context"]} || return 1\n'
for c in removed:
    script+=f'if [ -e "$WORK_DIR/{c["build_path"]}" ]; then\n [ "$(sha256sum "$WORK_DIR/{c["build_path"]}" | cut -d \' \' -f 1)" = {c["sha256"]} ] || return 1\nfi\n'
script+=install
for c in removed:
    script+=f'DELETE_FROM_WORK_DIR system "{c["build_path"][len("system/"):]}" || return 1\n'
script+="LOG '- Real S9+ custom identity; genuine KM3; unsupported consumers gated; standard framework retained'\n"
(M/'customize.sh').write_text(script,newline='\n')
(M/'README.md').write_text('''# Phonefarm consistency

Target star2lte, trust profile only. Payload hashes and known source/build
baselines are checked before writes. System/product/system_ext share one custom
Android16 build identity for real SM-G965F/star2lte. Vendor lineage remains
legacy stock-origin; retained secure-key OS/patch inputs are not patch claims.

Face/Bluetooth/cellular/eSE/UICC/donor AICore capabilities unsupported. Public
phone/telephony/providers/Bluetooth API classes retained. Product RRO disables
voice/SMS/mobile-data capabilities. Original SystemUI certificate retained;
null FaceManager is gated. Factory SAT consumer not constructed. Genuine KM3
and builtin Android compat replace an unsupported KM4 sharing advertisement;
there is no fake shared secret or crypto result. Eleven reviewed unused donor
APKs omitted in fresh builds. Current-user IMS/EasySetup removal uses keep-data.
Security decisions, keys, enrollment and EFS are not reset. Earlier validated
KG/Keystore code pair is persisted by the preceding build module.

Runtime acceptance is recorded separately. This module is not a tested
fresh-flash release ZIP. Temporary test/soak init services are not included.
''',newline='\n')
print('BUILD_MODULE_GENERATED_FILES='+str(len(manifest['changes'])))
