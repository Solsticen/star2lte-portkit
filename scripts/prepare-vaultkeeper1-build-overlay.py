from pathlib import Path
import hashlib,json,shutil,subprocess,tarfile
k=Path('/home/mkla1111/s9-port-build/port-kit')
s=k/'inspect/vaultkeeper1-candidate';m=json.loads((s/'manifest.json').read_text())
out=k/'overlay/unica/mods/zzzzzzzzzzzzzz_vaultkeeper1'
assert not out.exists()
b=out/'payload';b.mkdir(parents=True)
rows=[];rec={}
for rel,v in m['files'].items():
 src=s/rel;assert hashlib.sha256(src.read_bytes()).hexdigest()==v['sha256'],rel
 p=b/rel;p.parent.mkdir(parents=True,exist_ok=True)
 shutil.copyfile(src,p)
 if p.suffix=='.rc':
  t=p.read_text();assert t.count('    stdio_to_kmsg\n')==2;t=t.replace('    stdio_to_kmsg\n','');p.write_text(t)
 h=hashlib.sha256(p.read_bytes()).hexdigest()
 partition=rel.split('/')[0]
 dest='system/'+rel if partition=='system' else rel
 rec[rel]={**v,'sha256':h,'build_destination':dest,'diagnostics_removed':True if p.suffix=='.rc' else None}
 rows.append('|'.join([partition,dest,rel,h,v['mode'],v['context']]))
script='''SKIPUNZIP=1
[ "$TARGET_CODENAME" = star2lte ] || return 0
[ "${PORTKIT_TRUST_PROFILE:-false}" = true ] || return 0
type _EXYNOS9810_FINAL_SET_METADATA >/dev/null 2>&1 || return 1
# Genuine SM-G965F VaultKeeper HIDL1.0/Trustonic implementation.
# Executable code sections unchanged; private SONAME/NEEDED/RUNPATH metadata.
# No KG client, permission/ACL, enrollment, keys or launch API changes.
[ "$(sha256sum "$WORK_DIR/system/system/lib64/libvkjni.so" | cut -d ' ' -f 1)" = 05fd591d0bd737e32eb3de9f89abdf7d3e4bd05d8a2225ff5571da2da3a0d8b1 ] || return 1
# Validate every payload before copying any file.
while IFS='|' read -r VK_PART VK_DEST VK_REL VK_HASH VK_MODE VK_LABEL; do
    [ "$(sha256sum "$MODPATH/payload/$VK_REL" | cut -d ' ' -f 1)" = "$VK_HASH" ] || return 1
done < "$MODPATH/payload.tsv"
while IFS='|' read -r VK_PART VK_DEST VK_REL VK_HASH VK_MODE VK_LABEL; do
    mkdir -p "$(dirname "$WORK_DIR/$VK_DEST")" || return 1
    cp -f "$MODPATH/payload/$VK_REL" "$WORK_DIR/$VK_DEST" || return 1
    _EXYNOS9810_FINAL_SET_METADATA "$VK_PART" "$VK_DEST" 0 0 "$VK_MODE" "$VK_LABEL" || return 1
done < "$MODPATH/payload.tsv"
for VK_DIR in system/system/lib64/hw/vaultkeeper1 vendor/lib64/vaultkeeper1; do
    case "$VK_DIR" in
        system/*) VK_PART=system; VK_LABEL=u:object_r:system_lib_file:s0 ;;
        vendor/*) VK_PART=vendor; VK_LABEL=u:object_r:vendor_file:s0 ;;
    esac
    _EXYNOS9810_FINAL_SET_METADATA "$VK_PART" "$VK_DIR" 0 0 755 "$VK_LABEL" || return 1
done
LOG '- Restored genuine S9 VaultKeeper1.0 private backend'
unset VK_PART VK_DEST VK_REL VK_HASH VK_MODE VK_LABEL VK_DIR
'''
(out/'customize.sh').write_text(script)
(out/'payload.tsv').write_text('\n'.join(rows)+'\n')
r={'status':'BACKEND_RUNTIME_VERIFIED_FRONTEND_COMPATIBILITY_OUTSTANDING','files':rec,'verified':['Actual device linker closures/strong versioned symbol audit','Enforcing system UID vaultkeeperd/HIDL1.0 runtime','Genuine Trustonic initialize TAret0','Legacy KnoxGuard read-only initialized query TAret0','Existing TEE AES/GCM remains working'],'not_verified':['Full legacy KG service/client integration','Bluetooth compatibility','Rampart support (original ACL denies)'],'no_release_zip':True}
(out/'manifest.json').write_text(json.dumps(r,indent=2)+'\n')
subprocess.run(['bash','-n',str(out/'customize.sh')],check=True)
with tarfile.open(k/'inspect/vaultkeeper1-build-overlay.tar.gz','w:gz') as a:a.add(out,arcname=out.name)
# Keep build source in sync; no build/release is started here.
dst=k/'workspace/un1ca/mods'/out.name
assert not dst.exists();shutil.copytree(out,dst)
print('VAULTKEEPER1_BUILD_OVERLAY',len(rec),'FILES_SCRIPT_SYNTAX_PASS_NO_RELEASE')
