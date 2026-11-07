"""Create a separate B229-derived build candidate and audit the Bluetooth delta."""
from pathlib import Path
import argparse, hashlib, json, os, shutil, subprocess

parser = argparse.ArgumentParser()
parser.add_argument('--revision', choices=('v5', 'v6-1'), default='v5')
args = parser.parse_args()
if args.revision == 'v6-1':
    subprocess.run(['python3', str(Path(__file__).with_name('prepare-bluetooth-v6-1-build-tree.py'))], check=True)
    raise SystemExit(0)

k = Path('/home/mkla1111/s9-port-build/port-kit')
base = k / 'workspace/custom-s947b-u14d-vrr0-20261007'
new = k / 'workspace/custom-s947b-u14d-vrr0-bt5-20261008'
patch = k / 'patches/bluetooth-restore-v5'
expected = 'b229ea6a5f2d83836697b7e40a2bfebbeaf868532235da1084873188b1424851'
assert os.geteuid() == 0
assert not new.exists(), 'Refuse to overwrite an existing candidate'
assert json.loads((base / 'out/release.json').read_text())['sha256'] == expected
new.mkdir()
for name in ('tree', 'configs', 'patches'):
    subprocess.run(['cp', '-a', '--reflink=auto', str(base / name), str(new / name)], check=True)
for name in ('reference', 'images', 'payload', 'out'):
    (new / name).mkdir()
for part in ('system', 'vendor', 'odm'):
    (new / 'reference' / part).mkdir()
for name in ('file-inventory.json', 'provenance.json', 'profile.json', 'identity-patches.json',
             'compatibility-patches.json', 'kernel-build.exit', 'kernel-patch.json',
             'kernel-working-tree.patch', 'sgdisk.sha256', 'vrr-mode0-patch.json'):
    shutil.copy2(base / name, new / name)
(new / 'out/bootstrap').mkdir()
shutil.copy2(base / 'out/bootstrap/sgdisk-static', new / 'out/bootstrap/sgdisk-static')
(new / 'bluetooth-candidate-parent.json').write_text(json.dumps({
    'isolated_bluetooth_candidate': True, 'base_release_sha256': expected,
    'base_source_directory': str(base), 'source_device_partition_reads': False,
    'frozen_parent_modified': False}, indent=2))
subprocess.run(['python3', str(k / 'scripts/apply-bluetooth-restore-tree.py'),
                '--release-tree', str(new), '--patch-dir', str(patch), '--check-only'], check=True)
subprocess.run(['python3', str(k / 'scripts/apply-bluetooth-restore-tree.py'),
                '--release-tree', str(new), '--patch-dir', str(patch)], check=True)
before = json.loads((base / 'file-inventory.json').read_text())
after = json.loads((new / 'file-inventory.json').read_text())
plan = json.loads((patch / 'plan.json').read_text())
changed = []
for part in before:
    for rel in set(before[part]) | set(after[part]):
        if before[part].get(rel) != after[part].get(rel):
            changed.append(rel if part == 'system' else part + '/' + rel)
assert set(changed) == {r['path'] for r in plan['files']}, sorted(changed)
assert before['odm'] == after['odm']
for row in plan['files']:
    part = 'vendor' if row['path'].startswith('vendor/') else 'system'
    rel = row['path'].split('/', 1)[1] if part == 'vendor' else row['path']
    assert hashlib.sha256((new / 'tree' / part / rel).read_bytes()).hexdigest() == row['after']
    dest = new / 'patches' / part / rel
    dest.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy2(new / 'tree' / part / rel, dest)
report = dict(status='OS_TREE_DELTA_PASS_NOT_PACKAGED',
              parent_release_sha256=expected, changed_os_files=sorted(changed),
              odm_inventory_unchanged=True, boot_kernel_uptime_identity_unchanged=True,
              fresh_flash_test='NOT_RUN', g965n_bluetooth_test='NOT_RUN',
              no_phone_userdata_or_protected_state_read=True)
provenance = json.loads((new / 'provenance.json').read_text())
provenance.update(bluetooth_restore=report, bluetooth_runtime=plan['qualification'],
                  revision='VRR0-BT5-CANDIDATE')
(new / 'provenance.json').write_text(json.dumps(provenance, indent=2))
(new / 'bluetooth-tree-review.json').write_text(json.dumps(report, indent=2))
print(json.dumps(report, indent=2), flush=True)
