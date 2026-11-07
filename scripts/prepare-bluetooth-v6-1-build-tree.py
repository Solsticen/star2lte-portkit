"""Stage the nine-file V6.1 OS patch in a fresh, isolated B229 source clone.

This script does not build images, package a ROM, or read phone partitions.
The V5 candidate is not a migration input: V6.1 retains the B229 before hashes.
"""
from pathlib import Path
from collections import Counter
import argparse, errno, hashlib, json, os, re, shutil, stat, subprocess

parser = argparse.ArgumentParser()
parser.add_argument('--kit-root', type=Path, default=Path(__file__).resolve().parents[1])
parser.add_argument('--check-only', action='store_true', help='Validate source inputs without creating a candidate')
args = parser.parse_args()
k = args.kit_root.resolve(strict=True)
base = k / 'workspace/custom-s947b-u14d-vrr0-20261007'
new = k / 'workspace/custom-s947b-u14d-vrr0-bt6-1-20261009'
assert new.name not in ('custom-s947b-u14d-vrr0-20261007', 'universal-fn', 'fresh-g965n')
assert not new.exists(), 'Refuse to overwrite an existing candidate'
patch = k / 'patches/bluetooth-restore-v6-1'
expected = 'b229ea6a5f2d83836697b7e40a2bfebbeaf868532235da1084873188b1424851'
expected_inventory = '679e391ec47980f9970583c643e0a41f2763eeacda77484b98e1e1e93f286c6c'
expected_tables = {
    'fs_config-system': '92f039551d82176da8440ef2a9fcc17cebd9b1e5197b485453b8423821718214',
    'file_context-system': '440f14dd541be98b012f55b0614962716872f60e1188395d784d4803695cebad',
    'fs_config-vendor': '0cf36ec0e846f40b607609f70f3ce86815c03380c0e70e8413158589c2e020ee',
    'file_context-vendor': '94e345e241ba65f80e9adb09118e4b51ef4f18373e470692b6ec45f0ad9c5617',
    'fs_config-odm': 'd72fd9a5fde593f8a9e1459bc3d8e579b3e8858691ccc298c33f4358e4fe0f39',
    'file_context-odm': '0a9268e011fa4fb3a6534b316d820e5970786cd5b78567558bd240ccbc9a6560',
}

def sha(path):
    digest = hashlib.sha256()
    with path.open('rb') as source:
        while chunk := source.read(8 * 1024 * 1024): digest.update(chunk)
    return digest.hexdigest()

assert json.loads((base / 'out/release.json').read_text())['sha256'] == expected
plan = json.loads((patch / 'plan.json').read_text())
assert plan['revision'] == 'BLUETOOTH_V6_1_CANDIDATE' and plan['base_release_sha256'] == expected
assert len(plan['files']) == 9 and plan['user_or_device_state_payload'] is False
allowed = {
    'vendor/etc/init/android.hardware.bluetooth@1.0-service.rc',
    'vendor/etc/vintf/manifest.xml',
    'vendor/etc/vintf/manifest/bluetooth_audio.xml',
    'system/etc/permissions/portkit-phonefarm-unsupported.xml',
    'system/etc/portkit/phonefarm-consumers.sh',
    'system/framework/semwifi-service.jar',
    'system/lib64/libbluetooth_jni.so',
    'system/lib64/libportkit_btstore.so',
    'product/overlay/PhonefarmBluetoothDefaults.apk',
}
assert {row['path'] for row in plan['files']} == allowed
before = json.loads((base / 'file-inventory.json').read_text())
assert sha(base / 'file-inventory.json') == expected_inventory, 'Authoritative B229 inventory changed'
assert all(part in before and before[part]['.']['kind'] == stat.S_IFDIR for part in ('system', 'vendor', 'odm'))
for part in ('system', 'vendor', 'odm'):
    for relative, row in before[part].items():
        assert relative == '.' or (relative and not Path(relative).is_absolute() and '..' not in Path(relative).parts)
        assert '\\' not in relative and ':' not in relative and not any(c.isspace() for c in relative)
        assert row['kind'] in (stat.S_IFREG, stat.S_IFDIR, stat.S_IFLNK)
        assert all(type(row[field]) is int and row[field] >= 0 for field in ('uid', 'gid', 'mode'))
        assert row['mode'] <= 0o7777 and type(row.get('capability', 0)) is int and row.get('capability', 0) >= 0
        assert row['selinux'] and not any(c.isspace() for c in row['selinux'])
        if row['kind'] == stat.S_IFREG:
            assert len(row['sha256']) == 64 and all(c in '0123456789abcdef' for c in row['sha256'])
            assert type(row['size']) is int and row['size'] >= 0
        if row['kind'] == stat.S_IFLNK: assert isinstance(row['link'], str)
        if row['kind'] == stat.S_IFLNK: assert not row.get('capability_hex')
        if row.get('capability_hex'):
            assert row['kind'] == stat.S_IFREG and bytes.fromhex(row['capability_hex'])

def expected_metadata(row):
    return {field: row.get(field) for field in ('uid', 'gid', 'mode', 'selinux', 'capability_hex')}

def file_metadata(target):
    actual = target.lstat()
    result = dict(uid=actual.st_uid, gid=actual.st_gid, mode=stat.S_IMODE(actual.st_mode),
                  selinux=None, capability_hex=None)
    if os.name == 'posix':
        for attribute, field in (('security.selinux', 'selinux'), ('security.capability', 'capability_hex')):
            try:
                value = os.getxattr(target, attribute, follow_symlinks=False)
                result[field] = value.rstrip(b'\0').decode() if field == 'selinux' else value.hex()
            except OSError as error:
                if error.errno != errno.ENODATA: raise
    return result

def inspect_tree(directory, strict_metadata=False):
    differences, fields, counts = [], Counter(), {}
    total = 0
    directory = directory.resolve(strict=True)
    for part in ('system', 'vendor', 'odm'):
        root = directory / part
        assert root.is_dir() and not root.is_symlink()
        root.resolve().relative_to(directory)
        paths = {str(p.relative_to(root)).replace('\\', '/') for p in [root, *root.rglob('*')]
                 if 'lost+found' not in p.relative_to(root).parts}
        assert paths == set(before[part]), ('inventory paths', part)
        counts[part] = len(paths)
        for relative, row in before[part].items():
            target = root / relative
            actual = target.lstat()
            assert stat.S_IFMT(actual.st_mode) == row['kind'], str(target)
            if row['kind'] == stat.S_IFREG:
                assert actual.st_size == row['size'] and sha(target) == row['sha256'], str(target)
                total += actual.st_size
            if row['kind'] == stat.S_IFLNK:
                assert os.readlink(target) == row['link'], str(target)
                assert stat.S_IMODE(actual.st_mode) == 0o777, ('source-container symlink mode', str(target))
            observed = file_metadata(target)
            expected_row = expected_metadata(row)
            changed = {field: dict(before=observed[field], after=expected_row[field])
                       for field in expected_row if observed[field] != expected_row[field]}
            if changed:
                differences.append(dict(partition=part, path=relative, fields=changed))
                fields.update(changed.keys())
            if strict_metadata:
                # Btrfs cannot assign an ordinary symlink its requested EXT4
                # inode mode without following its target. Only this field may
                # differ; image inventory and fs_config remain authoritative.
                allowed_link_mode = row['kind'] == stat.S_IFLNK and observed['mode'] == 0o777 and set(changed) <= {'mode'}
                assert not changed or allowed_link_mode, ('OS metadata', str(target), changed)
    return dict(content_type_path_link_checks='PASS', partition_entries=counts, bytes_hashed=total,
                metadata_difference_count=len(differences), field_counts=dict(fields),
                metadata_differences=differences)

def metadata_tables(part):
    fs, contexts = [], []
    for relative, row in sorted(before[part].items()):
        entry = '' if relative == '.' else (relative if part == 'system' else part + '/' + relative)
        full = '/' if relative == '.' and part == 'system' else ('/' + part if relative == '.' else ('/' + relative if part == 'system' else '/' + part + '/' + relative))
        fs.append(f"{entry} {row['uid']} {row['gid']} {row['mode']:o} capabilities=0x{row.get('capability',0):x}")
        contexts.append(re.escape(full) + ' ' + row['selinux'])
    fs.append(('lost+found' if part == 'system' else part + '/lost+found') + ' 0 0 700 capabilities=0x0')
    contexts.append(re.escape('/lost+found' if part == 'system' else '/' + part + '/lost+found') + ' ' + before[part]['.']['selinux'])
    return {'fs_config-' + part: fs, 'file_context-' + part: contexts}

# The audited extraction has host UID/GID/modes and no SELinux labels. Its
# metadata is recorded, never trusted as OS metadata. The authoritative B229
# inventory and image metadata tables must agree before a clone can be created.
table_checks = {}
for part in ('system', 'vendor', 'odm'):
    for name, expected_lines in metadata_tables(part).items():
        source = base / 'configs' / name
        assert sha(source) == expected_tables[name], ('B229 metadata table changed', name)
        assert Counter(source.read_text().splitlines()) == Counter(expected_lines), ('table/inventory mismatch', name)
        table_checks[name] = dict(sha256=sha(source), inventory_line_multiset='PASS')
source_audit = inspect_tree(base / 'tree')
symlink_mode_exceptions = [dict(partition=part, path=relative, source_container_mode=0o777,
                                authoritative_image_mode=row['mode'])
                           for part in ('system', 'vendor', 'odm')
                           for relative, row in before[part].items()
                           if row['kind'] == stat.S_IFLNK and row['mode'] != 0o777]

def normalize_clone(directory):
    directory = directory.resolve(strict=True)
    assert directory == (new / 'tree').resolve(strict=True)
    directory.relative_to(new.resolve(strict=True))
    assert not directory.is_relative_to(base.resolve(strict=True))
    changes, fields = [], Counter()
    for part in ('system', 'vendor', 'odm'):
        root = directory / part
        for relative, row in before[part].items():
            target = root / relative
            target.parent.resolve().relative_to(directory)
            observed = file_metadata(target)
            wanted = expected_metadata(row)
            if row['kind'] == stat.S_IFLNK:
                assert observed['mode'] == 0o777
                wanted['mode'] = 0o777
            changed = {field: dict(before=observed[field], after=wanted[field])
                       for field in wanted if observed[field] != wanted[field]}
            if observed['uid'] != row['uid'] or observed['gid'] != row['gid']:
                os.chown(target, row['uid'], row['gid'], follow_symlinks=False)
            if row['kind'] != stat.S_IFLNK and observed['mode'] != row['mode']:
                os.chmod(target, row['mode'], follow_symlinks=False)
            if observed['selinux'] != row['selinux']:
                os.setxattr(target, 'security.selinux', row['selinux'].encode() + b'\0', follow_symlinks=False)
            # chown/chmod can clear a file's capability xattr. Re-read and restore
            # exact bytes after ownership/mode changes, even if it matched before.
            current_cap = file_metadata(target)['capability_hex']
            if current_cap != row.get('capability_hex'):
                if row.get('capability_hex'):
                    os.setxattr(target, 'security.capability', bytes.fromhex(row['capability_hex']), follow_symlinks=False)
                elif current_cap is not None:
                    os.removexattr(target, 'security.capability', follow_symlinks=False)
            assert file_metadata(target) == wanted, ('normalization failed', str(target))
            if changed:
                changes.append(dict(partition=part, path=relative, fields=changed))
                fields.update(changed.keys())
    return dict(normalized_path_count=len(changes), normalized_field_counts=dict(fields),
                normalized_paths=changes, frozen_parent_modified=False,
                authoritative_inventory_sha256=expected_inventory,
                source_symlink_mode_exception_count=len(symlink_mode_exceptions),
                source_symlink_mode_exceptions=symlink_mode_exceptions,
                reconstructed_image_symlink_mode_exception=False)

def source_location(relative):
    assert relative.split('/')[0] in ('system', 'product', 'vendor')
    assert '..' not in Path(relative).parts and '\\' not in relative and ':' not in relative
    part = 'vendor' if relative.startswith('vendor/') else 'system'
    rel = relative.split('/', 1)[1] if part == 'vendor' else relative
    target = base / 'tree' / part / rel
    target.resolve().relative_to((base / 'tree').resolve(strict=True))
    assert not target.is_symlink(), str(target)
    return part, rel, target

def baseline_file(relative, expected_hash):
    part, rel, target = source_location(relative)
    row = before[part][rel]
    assert target.is_file() and row['kind'] == stat.S_IFREG
    assert sha(target) == expected_hash == row['sha256'], relative
    assert target.stat().st_size == row['size'], relative

# Verify the exact baseline and all package inputs before creating any output.
assert {p.name for p in (patch / 'payload').iterdir()} == {r['payload'] for r in plan['files']}
for row in plan['files']:
    assert row['payload'] == row['path'].replace('/', '__')
    assert (row['uid'], row['gid'], row['mode']) == (0, 0, 0o644)
    source = patch / 'payload' / row['payload']
    assert source.is_file() and not source.is_symlink()
    assert source.resolve().parent == (patch / 'payload').resolve()
    assert sha(source) == row['after'] and source.stat().st_size == row['size'], row['path']
    if row['before'] is None:
        part, rel, target = source_location(row['path'])
        assert not target.exists() and rel not in before[part] and target.parent.is_dir(), row['path']
    else:
        baseline_file(row['path'], row['before'])
for relative, expected_hash in plan['unchanged_guards'].items(): baseline_file(relative, expected_hash)
copy_names = ('file-inventory.json', 'provenance.json', 'profile.json', 'identity-patches.json',
              'compatibility-patches.json', 'kernel-build.exit', 'kernel-patch.json',
              'kernel-working-tree.patch', 'sgdisk.sha256', 'vrr-mode0-patch.json')
assert all((base / name).is_file() for name in copy_names)
assert all((base / name).is_dir() for name in ('tree', 'configs', 'patches'))
assert (base / 'out/bootstrap/sgdisk-static').is_file()
if args.check_only:
    print('BLUETOOTH_V6_1_B229_SOURCE_AND_PAYLOAD_GUARDS_PASS')
    print(json.dumps(dict(authoritative_inventory_sha256=expected_inventory, metadata_tables=table_checks,
                          source_content_type_path_link_checks=source_audit['content_type_path_link_checks'],
                          source_entries=source_audit['partition_entries'], source_bytes_hashed=source_audit['bytes_hashed'],
                          planned_new_clone_normalized_paths=source_audit['metadata_difference_count'],
                          planned_fields_compared_to_image_inventory=source_audit['field_counts'],
                          planned_source_symlink_mode_exceptions=len(symlink_mode_exceptions),
                          reconstructed_image_symlink_mode_exception=False, frozen_parent_modified=False), indent=2))
    raise SystemExit(0)
assert os.name == 'posix' and os.geteuid() == 0, 'Linux root required for exact ownership and SELinux metadata'
new.mkdir()
for name in ('tree', 'configs', 'patches'):
    subprocess.run(['cp', '-a', '--reflink=auto', str(base / name), str(new / name)], check=True)
cloned_before = inspect_tree(new / 'tree')
normalization = normalize_clone(new / 'tree')
cloned_after = inspect_tree(new / 'tree', strict_metadata=True)
normalization.update(source_preflight=source_audit, cloned_content_checks_before=cloned_before['content_type_path_link_checks'],
                     cloned_content_checks_after=cloned_after['content_type_path_link_checks'],
                     strict_cloned_metadata_after='PASS_WITH_RECORDED_SOURCE_SYMLINK_MODE_EXCEPTION', metadata_tables=table_checks)
audit_path = new / 'bluetooth-source-metadata-normalization.json'
audit_path.write_text(json.dumps(normalization, indent=2))
normalization_summary = {key: value for key, value in normalization.items() if key not in ('normalized_paths', 'source_preflight', 'source_symlink_mode_exceptions')}
normalization_summary.update(audit_path=audit_path.name, audit_sha256=sha(audit_path))
for name in ('reference', 'images', 'payload', 'out'): (new / name).mkdir()
for part in ('system', 'vendor', 'odm'): (new / 'reference' / part).mkdir()
for name in copy_names: shutil.copy2(base / name, new / name)
(new / 'out/bootstrap').mkdir()
shutil.copy2(base / 'out/bootstrap/sgdisk-static', new / 'out/bootstrap/sgdisk-static')
(new / 'bluetooth-candidate-parent.json').write_text(json.dumps(dict(
    isolated_bluetooth_candidate=True, base_release_sha256=expected,
    patch_revision=plan['revision'], base_source_directory=str(base),
    source_device_partition_reads=False, frozen_parent_modified=False), indent=2))
command = ['python3', str(k / 'scripts/apply-bluetooth-restore-tree.py'),
           '--release-tree', str(new), '--patch-dir', str(patch)]
subprocess.run(command + ['--check-only'], check=True)
subprocess.run(command, check=True)
after = json.loads((new / 'file-inventory.json').read_text())
changed = []
for part in before:
    for rel in set(before[part]) | set(after[part]):
        if before[part].get(rel) != after[part].get(rel):
            changed.append(rel if part == 'system' else part + '/' + rel)
assert set(changed) == {r['path'] for r in plan['files']} and len(changed) == 9, sorted(changed)
assert before['odm'] == after['odm']
for row in plan['files']:
    part = 'vendor' if row['path'].startswith('vendor/') else 'system'
    rel = row['path'].split('/', 1)[1] if part == 'vendor' else row['path']
    assert sha(new / 'tree' / part / rel) == row['after']
    dest = new / 'patches' / part / rel
    dest.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy2(new / 'tree' / part / rel, dest)
report = dict(status='OS_TREE_DELTA_PASS_NOT_PACKAGED', parent_release_sha256=expected,
              patch_revision=plan['revision'], changed_os_files=sorted(changed),
              odm_inventory_unchanged=True, boot_kernel_uptime_identity_unchanged=True,
              fresh_flash_test='NOT_RUN', g965n_bluetooth_test='NOT_RUN',
              no_phone_userdata_or_protected_state_read=True,
              qualification=plan['qualification'], source_metadata_normalization=normalization_summary)
provenance = json.loads((new / 'provenance.json').read_text())
provenance.update(bluetooth_restore=report, bluetooth_runtime=plan['qualification'],
                  bluetooth_storage_build=plan['storage_build'], source_metadata_normalization=normalization_summary,
                  revision='VRR0-BT61-CANDIDATE')
(new / 'provenance.json').write_text(json.dumps(provenance, indent=2))
(new / 'bluetooth-tree-review.json').write_text(json.dumps(report, indent=2))
print(json.dumps(report, indent=2), flush=True)
