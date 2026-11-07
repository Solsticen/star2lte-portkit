from pathlib import Path
import hashlib,json,shutil,subprocess
K=Path('/home/mkla1111/s9-port-build/port-kit');R=K/'inspect/phonefarm-consistency';C=R/'build-candidates';U=K/'workspace/un1ca'
names=['z'*23+'_zz_genuine_kg_compat','z'*24+'_phonefarm_consistency']
manifest=json.loads((R/'manifest-buildcheck.json').read_text())
source=C/names[1]/'payload'
for c in manifest['changes']:
 assert hashlib.sha256((source/c['payload']).read_bytes()).hexdigest()==c['after'],c['path']
for name in names:subprocess.run(['bash','-n',str(C/name/'customize.sh')],check=True)
# Registration only after runtime acceptance, supplied by the invoking operator.
accept=json.loads((R/'runtime-acceptance.json').read_text())
assert accept['core_and_targeted_consumers_pass'] and accept['brightness_permission_fixed']
for base in [K/'overlay/unica/mods',U/'unica/mods']:
 for name in names:
  dst=base/name
  if dst.exists():
   # Update only this chat's exact candidate module; retain any previous snapshot.
   old={str(p.relative_to(dst)):hashlib.sha256(p.read_bytes()).hexdigest() for p in dst.rglob('*') if p.is_file()}
   (R/(name+'-before-sync.json')).write_text(json.dumps(old,indent=2))
  shutil.copytree(C/name,dst,dirs_exist_ok=True)
  for p in (C/name).rglob('*'):
   if p.is_file():assert hashlib.sha256(p.read_bytes()).digest()==hashlib.sha256((dst/p.relative_to(C/name)).read_bytes()).digest()
print('VALIDATED_BUILD_MODULES_SYNCED_TO_KIT_AND_ACTIVE_UN1CA')
