from pathlib import Path
import hashlib,json,shutil,subprocess
K=Path('/home/mkla1111/s9-port-build/port-kit');B=K/'workspace/custom-s947b-u14d-20261007';R=K/'workspace/custom-s947b-u14d-vrr0-20261007'
assert not R.exists();R.mkdir()
for name in ('tree','configs','patches'):
 subprocess.run(['cp','-a','--reflink=auto',str(B/name),str(R/name)],check=True)
for name in ('reference','images','payload','out'):(R/name).mkdir()
for part in ('system','vendor','odm'):(R/'reference'/part).mkdir()
for name in ('file-inventory.json','provenance.json','profile.json','identity-patches.json','compatibility-patches.json','kernel-build.exit','kernel-patch.json','kernel-working-tree.patch','sgdisk.sha256'):
 shutil.copy2(B/name,R/name)
(R/'out/bootstrap').mkdir();shutil.copy2(B/'out/bootstrap/sgdisk-static',R/'out/bootstrap/sgdisk-static')
patch=json.loads((B/'runtime-fix/vrr-mode0-patch.json').read_text());p=R/'tree/system/system/framework/framework.jar'
assert hashlib.sha256(p.read_bytes()).hexdigest()==patch['source_sha256'];new=(B/'runtime-fix/framework-vrr-mode0.jar').read_bytes();assert hashlib.sha256(new).hexdigest()==patch['target_sha256']
p.write_bytes(new)
inv=json.loads((R/'file-inventory.json').read_text());inv['system']['system/framework/framework.jar'].update(size=len(new),sha256=patch['target_sha256']);(R/'file-inventory.json').write_text(json.dumps(inv,indent=2))
cp=R/'patches/system/system/framework/framework.jar';cp.parent.mkdir(parents=True,exist_ok=True);cp.write_bytes(new)
(R/'vrr-mode0-patch.json').write_text(json.dumps(patch,indent=2))
prov=json.loads((R/'provenance.json').read_text());prov.update(capability_gate=patch,parent_custom_release='89a6d18a387423887a873bb2549c9e6ffbd57ffaad0e3f3391adf388001501e0',revision='VRR0',runtime_qualification='F trigger test passed; F/N soak pending; no fresh wipe repeated')
(R/'provenance.json').write_text(json.dumps(prov,indent=2))
print('VRR0_CLEAN_RELEASE_TREE_READY',str(R))
