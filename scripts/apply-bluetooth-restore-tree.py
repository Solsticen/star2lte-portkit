"""Apply the pinned Bluetooth OS delta to an isolated audited Linux build tree.

This is a source-tree operation, not a flasher or an extractor of phone state.
The caller must copy the B229 build directory first. Frozen releases must remain
unchanged. The image builder subsequently verifies every OS inode and hash.
"""
from pathlib import Path, PurePosixPath
import argparse, copy, hashlib, json, os, re, stat

parser = argparse.ArgumentParser()
parser.add_argument('--release-tree', required=True, type=Path,
                    help='Isolated build directory containing tree/ and file-inventory.json')
parser.add_argument('--patch-dir', required=True, type=Path)
parser.add_argument('--check-only', action='store_true')
args = parser.parse_args()
release = args.release_tree.resolve(strict=True)
assert release.name not in ('custom-s947b-u14d-vrr0-20261007', 'universal-fn', 'fresh-g965n'), 'Do not mutate frozen source trees'
tree = (release / 'tree').resolve(strict=True)
tree.relative_to(release)
patch = args.patch_dir.resolve(strict=True)
plan = json.loads((patch / 'plan.json').read_text())
marker = json.loads((release / 'bluetooth-candidate-parent.json').read_text())
assert marker['isolated_bluetooth_candidate'] is True
assert marker['base_release_sha256'] == plan['base_release_sha256']
inventory = json.loads((release / 'file-inventory.json').read_text())
v5_allowed = {
    'vendor/etc/init/android.hardware.bluetooth@1.0-service.rc',
    'vendor/etc/vintf/manifest.xml',
    'vendor/etc/vintf/manifest/bluetooth_audio.xml',
    'system/etc/permissions/portkit-phonefarm-unsupported.xml',
    'system/etc/portkit/phonefarm-consumers.sh',
    'system/framework/semwifi-service.jar',
    'system/lib64/libbluetooth_jni.so',
    'product/overlay/PhonefarmBluetoothDefaults.apk'
}
allowed_by_revision = {
    'BLUETOOTH_V5_CANDIDATE': v5_allowed,
    'BLUETOOTH_V6_1_CANDIDATE': v5_allowed | {'system/lib64/libportkit_btstore.so'},
}
assert plan['revision'] in allowed_by_revision, 'Unknown Bluetooth patch revision'
allowed = allowed_by_revision[plan['revision']]
assert {r['path'] for r in plan['files']} == allowed and len(plan['files']) == len(allowed)
assert plan['base_release_sha256'] == 'b229ea6a5f2d83836697b7e40a2bfebbeaf868532235da1084873188b1424851'
assert not marker.get('patch_revision') or marker['patch_revision'] == plan['revision']
assert plan['user_or_device_state_payload'] is False

def relative_path(value):
    assert isinstance(value, str) and value and '\\' not in value and ':' not in value
    assert not any(c.isspace() for c in value), value
    p = PurePosixPath(value)
    assert not p.is_absolute() and '..' not in p.parts and str(p) == value, value
    return p

def valid_hash(value):
    return isinstance(value, str) and re.fullmatch('[0-9a-f]{64}', value) is not None

# Validate every row needed to generate image metadata before changing any OS
# file. A malformed unrelated row must not fail midway through applying a patch.
for part in ('system', 'vendor', 'odm'):
    assert isinstance(inventory.get(part), dict) and '.' in inventory[part], part
    assert inventory[part]['.']['kind'] == stat.S_IFDIR, part
    for relative, row in inventory[part].items():
        if relative != '.': relative_path(relative)
        assert row['kind'] in (stat.S_IFREG, stat.S_IFDIR, stat.S_IFLNK), (part, relative)
        for field in ('uid', 'gid', 'mode'):
            assert type(row[field]) is int and row[field] >= 0, (part, relative, field)
        assert row['mode'] <= 0o7777, (part, relative)
        assert isinstance(row['selinux'], str) and row['selinux'] and not any(c.isspace() for c in row['selinux'])
        assert type(row.get('capability', 0)) is int and row.get('capability', 0) >= 0
        if row['kind'] == stat.S_IFREG:
            assert valid_hash(row['sha256']) and type(row['size']) is int and row['size'] >= 0
        if row['kind'] == stat.S_IFLNK: assert isinstance(row['link'], str)

def sha(path):
    digest = hashlib.sha256()
    with path.open('rb') as source:
        while chunk := source.read(8 * 1024 * 1024): digest.update(chunk)
    return digest.hexdigest()

def verify_inventory(root, rows):
    assert not root.is_symlink() and root.is_dir(), str(root)
    root.resolve().relative_to(tree)
    paths = {str(p.relative_to(root)).replace('\\', '/') for p in [root, *root.rglob('*')]
             if 'lost+found' not in p.relative_to(root).parts}
    assert paths == set(rows), ('inventory paths', str(root), sorted(paths - set(rows)), sorted(set(rows) - paths))
    for relative, row in rows.items():
        target = root / relative
        actual = target.lstat()
        assert stat.S_IFMT(actual.st_mode) == row['kind'], str(target)
        if row['kind'] == stat.S_IFREG:
            assert actual.st_size == row['size'] and sha(target) == row['sha256'], str(target)
        if row['kind'] == stat.S_IFLNK: assert os.readlink(target) == row['link'], str(target)
        if os.name == 'posix':
            # This verifies an extracted source container, never a reconstructed
            # image. Ordinary Linux symlinks have their own fixed mode0777;
            # fs_config/inventory retain the requested EXT4 inode mode, which
            # the image builder must verify exactly without this exception.
            source_mode = 0o777 if row['kind'] == stat.S_IFLNK else row['mode']
            assert (actual.st_uid, actual.st_gid, stat.S_IMODE(actual.st_mode)) == (row['uid'], row['gid'], source_mode), str(target)
            assert os.getxattr(target, 'security.selinux', follow_symlinks=False).rstrip(b'\0').decode() == row['selinux'], str(target)
            capabilities = os.getxattr(target, 'security.capability', follow_symlinks=False).hex() if 'security.capability' in os.listxattr(target, follow_symlinks=False) else None
            assert capabilities == row.get('capability_hex'), str(target)

for part in ('system', 'vendor', 'odm'): verify_inventory(tree / part, inventory[part])

def location(relative):
    relative_path(relative)
    assert relative.split('/')[0] in ('system', 'product', 'vendor')
    assert '..' not in Path(relative).parts
    part = 'vendor' if relative.startswith('vendor/') else 'system'
    rel = relative.split('/', 1)[1] if part == 'vendor' else relative
    p = tree / part / rel
    p.resolve().relative_to(tree)
    assert not p.is_symlink(), str(p)
    return part, rel, p

def inventory_matches(part, rel, target, current):
    old = inventory[part][rel]
    actual = target.lstat()
    assert stat.S_ISREG(actual.st_mode) and old['kind'] == stat.S_IFREG, str(target)
    assert old['sha256'] == current and old['size'] == actual.st_size, str(target)
    if os.name == 'posix':
        assert (actual.st_uid, actual.st_gid, stat.S_IMODE(actual.st_mode)) == (old['uid'], old['gid'], old['mode']), str(target)
        assert os.getxattr(target, 'security.selinux').rstrip(b'\0').decode() == old['selinux'], str(target)
        actual_cap = os.getxattr(target, 'security.capability').hex() if 'security.capability' in os.listxattr(target) else None
        assert actual_cap == old.get('capability_hex'), str(target)
    return old

# Finish all guards before writing a single OS file.
for relative, expected in plan['unchanged_guards'].items():
    part, rel, target = location(relative)
    assert valid_hash(expected) and sha(target) == expected, relative
    inventory_matches(part, rel, target, expected)
payload = (patch / 'payload').resolve(strict=True)
assert {p.name for p in payload.iterdir()} == {r['payload'] for r in plan['files']}, 'Unexpected source payload entry'
checked = []
for row in plan['files']:
    assert row['payload'] == row['path'].replace('/', '__'), row['path']
    assert row['before'] is None or valid_hash(row['before']), row['path']
    assert valid_hash(row['after']) and type(row['size']) is int and row['size'] > 0
    assert (row['uid'], row['gid'], row['mode']) == (0, 0, 0o644), row['path']
    expected_label = 'u:object_r:vendor_configs_file:s0' if row['path'].startswith('vendor/') else ('u:object_r:system_lib_file:s0' if row['path'].startswith('system/lib64/') else 'u:object_r:system_file:s0')
    assert row['selinux'] == expected_label, row['path']
    part, rel, target = location(row['path'])
    source = patch / 'payload' / row['payload']
    assert not source.is_symlink() and source.is_file() and source.resolve().parent == payload
    assert sha(source) == row['after'] and source.stat().st_size == row['size'], row['path']
    current = sha(target) if target.exists() else None
    assert current in (row['before'], row['after']), (row['path'], current)
    if target.exists():
        old = inventory_matches(part, rel, target, current)
        assert not old.get('capability') and not old.get('capability_hex'), row['path']
        assert (old['uid'], old['gid'], old['mode'], old['selinux']) == (row['uid'], row['gid'], row['mode'], row['selinux']), row['path']
        assert target.stat().st_nlink == 1, 'Refuse to modify a shared OS inode'
    else:
        assert rel not in inventory[part] and target.parent.is_dir(), row['path']
    checked.append((row, part, rel, target, source))

updated = copy.deepcopy(inventory)
for row, part, rel, target, source in checked:
    updated[part][rel] = dict(kind=stat.S_IFREG, uid=row['uid'], gid=row['gid'], mode=row['mode'],
                            selinux=row['selinux'], size=row['size'], sha256=row['after'])

# Prepare both metadata tables and validate all output locations before the
# first OS write. Check-only performs the same source/inventory guards.
outputs = {}
for part in ('system', 'vendor'):
    fs, contexts = [], []
    for relative, row in sorted(updated[part].items()):
        entry = '' if relative == '.' else (relative if part == 'system' else part + '/' + relative)
        full = '/' if relative == '.' and part == 'system' else ('/' + part if relative == '.' else ('/' + relative if part == 'system' else '/' + part + '/' + relative))
        fs.append(f"{entry} {row['uid']} {row['gid']} {row['mode']:o} capabilities=0x{row.get('capability',0):x}")
        contexts.append(re.escape(full) + ' ' + row['selinux'])
    fs.append(('lost+found' if part == 'system' else part + '/lost+found') + ' 0 0 700 capabilities=0x0')
    contexts.append(re.escape('/lost+found' if part == 'system' else '/' + part + '/lost+found') + ' ' + updated[part]['.']['selinux'])
    outputs[release / 'configs' / ('fs_config-' + part)] = '\n'.join(fs) + '\n'
    outputs[release / 'configs' / ('file_context-' + part)] = '\n'.join(contexts) + '\n'
outputs[release / 'file-inventory.json'] = json.dumps(updated, indent=2)
outputs[release / 'bluetooth-restore-plan.json'] = json.dumps(plan, indent=2)
for path in outputs:
    assert path.parent.is_dir() and not path.is_symlink(), str(path)
    path.resolve().relative_to(release)
if args.check_only:
    print('BLUETOOTH_TREE_ALL_INPUT_GUARDS_PASS')
    raise SystemExit(0)
assert os.name == 'posix' and os.geteuid() == 0, 'Linux root required for exact ownership and SELinux metadata'
for row, part, rel, target, source in checked:
    # Writing an existing inode preserves unrelated OS metadata. The inserted
    # resource-only RRO receives explicit metadata and an inventory row.
    target.write_bytes(source.read_bytes())
    os.chown(target, row['uid'], row['gid'])
    os.chmod(target, row['mode'])
    os.setxattr(target, 'security.selinux', row['selinux'].encode() + b'\0')
    actual = target.stat()
    assert sha(target) == row['after']
    assert (actual.st_uid, actual.st_gid, stat.S_IMODE(actual.st_mode)) == (row['uid'], row['gid'], row['mode'])
    assert os.getxattr(target, 'security.selinux').rstrip(b'\0').decode() == row['selinux']
for path, content in outputs.items(): path.write_text(content)
print('BLUETOOTH_TREE_OS_DELTA_APPLIED', len(checked))
