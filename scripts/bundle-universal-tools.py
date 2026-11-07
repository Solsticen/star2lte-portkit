"""Build the portable deployment bundle; excludes device logs/private state."""
from pathlib import Path
import hashlib,json,zipfile
root=Path(__file__).resolve().parents[2];out=root/'outputs/universal-fn-20261007'
release=json.loads((out/'release.json').read_text(encoding='utf-8-sig'))
archive=out/'PortKit_Universal_DeploymentTools.zip'
items={name:out/name for name in ('Deploy-Universal.py','README.md','STATUS.md','QUALIFICATION.md','release.json',
    'build-manifest.json','provenance.json','compatibility-patches.json','file-inventory.json',
    'PortKit_Universal_G965FN_Android16-sign.zip.sha256','bootstrap/sgdisk-static')}
for name in ('stage-universal-clean-tree.py','build-universal-clean-images.py','package-universal-fn.py',
             'build-recovery-sgdisk.sh','universal-preflight.sh','universal-stage-check.sh',
             'universal-stage-fresh.sh','universal-prepare-layout.sh','deploy-universal.py',
             'test-universal-deployment.py','universal-soak-15m.sh',
             'review-universal-soak.py','bundle-universal-tools.py'):
    items['source/'+name]=root/'port-kit/scripts'/name
for name in ('gptfdisk-1.0.10.tar.gz','popt-1.19.tar.gz','util-linux-2.40.2.tar.xz'):
    items['tool-source/'+name]=out/'tool-source'/name
assert all(path.is_file() for path in items.values())
assert hashlib.sha256(items['bootstrap/sgdisk-static'].read_bytes()).hexdigest()=='559e4ebc2fea520f897cf0382bbedd1b7e64d58b819c20c1b52e4b1b43a17631'
lock={name:hashlib.sha256(path.read_bytes()).hexdigest() for name,path in items.items()}
with zipfile.ZipFile(archive,'w',compression=zipfile.ZIP_DEFLATED,compresslevel=6) as z:
    for name,path in items.items():z.write(path,name)
    z.writestr('bundle-files.sha256.json',json.dumps(lock,indent=2))
with zipfile.ZipFile(archive) as z:
    assert z.testzip() is None and len(z.namelist())==len(set(z.namelist()))
    for name,expected in lock.items():assert hashlib.sha256(z.read(name)).hexdigest()==expected
record={'tools_zip':archive.name,'size':archive.stat().st_size,'sha256':hashlib.sha256(archive.read_bytes()).hexdigest(),
        'rom_sha256':release['sha256'],'bundle_crc_and_file_hashes':'PASS','device_logs_included':False,
        'private_keys_or_device_state_included':False}
(out/'deployment-bundle.json').write_text(json.dumps(record,indent=2))
print(json.dumps(record,indent=2))
