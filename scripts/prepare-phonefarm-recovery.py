import json
from pathlib import Path
root=Path('outputs/debug-20261006/phonefarm-consistency')
report=json.loads((root/'cleanup-manifest.json').read_text())
def recovery(p):
 if p.startswith('/system/'):return p.replace('/system/','/system_root/system/',1)
 if p.startswith('/product/'):return p.replace('/product/','/system_root/product/',1)
 return p

def saved(c):
 # The existing SystemUI backup is large; keep its code outside the small CACHE partition.
 if c['path']=='/system/system_ext/priv-app/SystemUI/SystemUI.apk':
  return '/data/local/tmp/portkit-systemui-face/SystemUI-before.apk'
 if c['path']=='/system/framework/services.jar':
  return '/data/local/tmp/portkit-phonefarm-code-before/services-before.jar'
 if c['path']=='/vendor/etc/init/android.hardware.keymaster@4.0-service.rc':
  return '/cache/portkit-km3-before/keymaster4.rc'
 if c['path']=='/vendor/etc/selinux/precompiled_sepolicy':
  return '/cache/portkit-panel-label-before/policy-before.bin'
 if c['path']=='/vendor/etc/selinux/vendor_sepolicy.cil':
  return '/cache/portkit-panel-label-before/vendor-before.cil'
 return '$SAVE/'+c['payload']
common='''#!/sbin/sh
set -eu
[ -x /sbin/twrp ]
[ "$(getprop ro.boot.em.model)" = SM-G965F ]
mountpoint -q /system_root
mountpoint -q /vendor
SRC=/data/local/tmp/portkit-phonefarm-cleanup
SAVE=/cache/portkit-phonefarm-before
sha() { sha256sum "$1" | cut -d ' ' -f 1; }
put() {
 mkdir -p "$(dirname "$2")"
 cp "$1" "$2.portkit-pf-next"
 chown "${4:-0:0}" "$2.portkit-pf-next"
 chmod 0644 "$2.portkit-pf-next"
 chcon "$3" "$2.portkit-pf-next" || true
 ls -lZ "$2.portkit-pf-next" | grep -q "$3"
 [ "$(sha "$1")" = "$(sha "$2.portkit-pf-next")" ]
 mv "$2.portkit-pf-next" "$2"
}
restore() {
'''
precheck=''; backup=''; install='';rollbackchecks=''
for c in report['changes']:
 p=recovery(c['path']);n=c['payload'];context=c.get('context') or ('u:object_r:vendor_configs_file:s0' if c['kind']=='vendor' and '/etc/' in p else 'u:object_r:vendor_file:s0' if c['kind']=='vendor' else 'u:object_r:system_file:s0')
 c['context']=context;c['recovery']=p
 saved_path=saved(c)
 owner=c.get('owner','0:0')
 precheck+=f'[ "$(sha "$SRC/{n}")" = {c["after"]} ]\n'
 if c['before']:
  precheck+=f'[ "$(sha "{p}")" = {c["before"]} ]\n'
  backup+=f'[ -e "{saved_path}" ] || cp "{p}" "{saved_path}"\n[ "$(sha "{saved_path}")" = {c["before"]} ]\n'
  common+=f'put "{saved_path}" "{p}" {context} {owner}\n'
  rollbackchecks+=f'[ "$(sha "{saved_path}")" = {c["before"]} ]\ncase "$(sha "{p}")" in {c["before"]}|{c["after"]}) ;; *) exit 1 ;; esac\n'
 else:
  precheck+=f'[ ! -e "{p}" ] && [ ! -L "{p}" ]\n'
  common+=f'if [ -e "{p}" ]; then [ "$(sha "{p}")" = {c["after"]} ] && rm "{p}"; fi\n'
  rollbackchecks+=f'if [ -e "{p}" ]; then [ "$(sha "{p}")" = {c["after"]} ]; fi\n'
 install+=f'put "$SRC/{n}" "{p}" {context} {owner}\n[ "$(sha "{p}")" = {c["after"]} ]\n'
for c in report.get('removed_code_packages',[]):
 p=recovery(c['path']); original='$SAVE/TasManager.apk'
 assert c['package']=='com.sec.tasmanager'
 common+=f'put "{original}" "{p}" u:object_r:system_file:s0\n'
 rollbackchecks+=f'[ "$(sha "{original}")" = {c["sha256"]} ]\nif [ -e "{p}" ]; then [ "$(sha "{p}")" = {c["sha256"]} ]; fi\n'
common+='}\n'
tail='''sync
mount -o remount,ro /system_root
mount -o remount,ro /vendor
'''
script=common+precheck+'''if [ "${1:-}" = --check ]; then echo PHONEFARM_CLEANUP_PRECHECK_PASS; exit 0; fi
mkdir -p "$SAVE"; chmod 0700 "$SAVE"
'''+backup+'''success=0
finish() {
 result=$?
 trap - EXIT
 set +e
 if [ "$success" != 1 ]; then restore || result=1; fi
 sync
 mount -o remount,ro /system_root || result=1
 mount -o remount,ro /vendor || result=1
 exit "$result"
}
mount -o remount,rw /system_root
mount -o remount,rw /vendor
trap finish EXIT
'''+install+'''success=1
echo PHONEFARM_CLEANUP_INSTALLED
'''
rollback=common+rollbackchecks+'''mount -o remount,rw /system_root
mount -o remount,rw /vendor
trap 'sync; mount -o remount,ro /system_root; mount -o remount,ro /vendor' EXIT
restore
echo PHONEFARM_CLEANUP_CODE_ROLLBACK_COMPLETE
'''
for n,s in [('recovery-install-phonefarm-cleanup.sh',script),('recovery-rollback-phonefarm-cleanup.sh',rollback)]:
 Path('port-kit/scripts',n).write_text(s,encoding='utf-8',newline='\n')
(root/'cleanup-manifest.json').write_text(json.dumps(report,indent=2))
print('RECOVERY_SCRIPTS_PREPARED_FILES='+str(len(report['changes'])))
