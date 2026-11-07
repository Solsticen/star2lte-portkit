"""Build SYSTEM and VENDOR for an isolated, nine-file Bluetooth V6.1 candidate.

ODM and both physical-model BOOT files are copied byte for byte from the pinned
B229 release. No phone partitions, runtime state, or new kernels are inputs.
--check-only runs all input guards without making images or changing the tree.
"""
from pathlib import Path, PurePosixPath
import argparse
import copy
import gzip
import hashlib
import json
import os
import re
import shutil
import stat
import struct
import subprocess
import uuid

BASE_NAME = 'custom-s947b-u14d-vrr0-20261007'
CANDIDATE_NAME = 'custom-s947b-u14d-vrr0-bt6-1-20261009'
BASE_ZIP = 'PortKit_Custom_S947B_G965FN_U14D_VRR0_Android16-sign.zip'
BASE_SHA = 'b229ea6a5f2d83836697b7e40a2bfebbeaf868532235da1084873188b1424851'
REVISION = 'BLUETOOTH_V6_1_CANDIDATE'
SIZES = {'system': 9961472000, 'vendor': 1363148800, 'odm': 734003200}
BOOT_PINS = {
    'SM-G965F': ('4dc684c4b9682c0180ab58d784d527da20f7c6c50b59c9ed31fb88ae5d237085', 38973456,
                 'MACH_EXYNOS9810_STAR2LTE_EUR_OPEN'),
    'SM-G965N': ('bbd0cd533ad88ff1ff32e9287688c02493d9220bfc13bcdc4530fe78b6dc9ccc', 39202832,
                 'MACH_EXYNOS9810_STAR2LTE_KOR'),
}
ODM_SHA = 'b3b3dc5cb9490657d075c7968f1d9c74eaa976cac9e9aea67822bfadea80d0e4'
ODM_COMPRESSED_SHA = 'cf00c7f0647e4318cd9c1e046852ab4363bee3fd7cb6bf1e33a7877064f9014d'
ALLOWED_DELTA = {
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


def sha(path):
    digest = hashlib.sha256()
    with path.open('rb') as source:
        while block := source.read(8 * 1024 * 1024): digest.update(block)
    return digest.hexdigest()


def read_json(path):
    assert path.is_file() and not path.is_symlink(), str(path)
    return json.loads(path.read_text())


def safe_candidate_name(name):
    assert isinstance(name, str) and re.fullmatch(r'custom-s947b-u14d-vrr0-bt6-1-[0-9]{8}', name), 'Use a separate Bluetooth V6.1 candidate directory'
    assert name not in (BASE_NAME, 'universal-fn', 'fresh-g965n')
    return name


def safe_relative(relative):
    assert isinstance(relative, str) and relative and '\\' not in relative and ':' not in relative
    assert not any(c.isspace() for c in relative)
    path = PurePosixPath(relative)
    assert not path.is_absolute() and '..' not in path.parts and str(path) == relative, relative
    return path


def location(relative):
    safe_relative(relative)
    assert relative.split('/')[0] in ('system', 'product', 'vendor'), relative
    part = 'vendor' if relative.startswith('vendor/') else 'system'
    return part, relative.split('/', 1)[1] if part == 'vendor' else relative


def verify_inventory(root, rows, source_container=False):
    """Verify all OS inodes, labels, capabilities, symlink targets, and hashes."""
    assert root.is_dir() and not root.is_symlink(), str(root)
    paths = {str(path.relative_to(root)) for path in [root, *root.rglob('*')]
             if 'lost+found' not in path.relative_to(root).parts}
    assert paths == set(rows), ('OS inode set differs', str(root), sorted(paths - set(rows)), sorted(set(rows) - paths))
    lost = root / 'lost+found'
    if lost.exists():
        assert lost.is_dir() and not lost.is_symlink() and not list(lost.iterdir()), 'Unexpected contents in lost+found'
    for relative, row in rows.items():
        if relative != '.': safe_relative(relative)
        path = root / relative
        current = path.lstat()
        assert row['kind'] in (stat.S_IFDIR, stat.S_IFREG, stat.S_IFLNK), (relative, 'Special inode prohibited')
        # Linux source-container symlinks expose0777 and cannot be chmod'd
        # without following the target. Requested inode modes stay in the
        # authoritative tables and are verified strictly on the EXT4 image.
        expected_mode = 0o777 if source_container and row['kind'] == stat.S_IFLNK else row['mode']
        assert (stat.S_IFMT(current.st_mode), current.st_uid, current.st_gid, stat.S_IMODE(current.st_mode)) == (
            row['kind'], row['uid'], row['gid'], expected_mode), ('OS inode metadata differs', str(root), relative)
        assert os.getxattr(path, 'security.selinux', follow_symlinks=False).rstrip(b'\0').decode() == row['selinux'], ('SELinux label differs', relative)
        if row['kind'] == stat.S_IFREG:
            assert current.st_size == row['size'] and sha(path) == row['sha256'], ('OS content differs', relative)
        if row['kind'] == stat.S_IFLNK:
            assert os.readlink(path) == row['link'], ('Symlink differs', relative)
        actual_cap = os.getxattr(path, 'security.capability', follow_symlinks=False).hex() if 'security.capability' in os.listxattr(path, follow_symlinks=False) else None
        assert actual_cap == row.get('capability_hex'), ('Linux capability differs', relative)


def expected_metadata(rows, part):
    fs, contexts = [], []
    for relative, row in rows.items():
        entry = '' if relative == '.' else (relative if part == 'system' else part + '/' + relative)
        full = '/' if relative == '.' and part == 'system' else ('/' + part if relative == '.' else ('/' + relative if part == 'system' else '/' + part + '/' + relative))
        fs.append(f"{entry} {row['uid']} {row['gid']} {row['mode']:o} capabilities=0x{row.get('capability', 0):x}")
        contexts.append(re.escape(full) + ' ' + row['selinux'])
    fs.append(('lost+found' if part == 'system' else part + '/lost+found') + ' 0 0 700 capabilities=0x0')
    contexts.append(re.escape('/lost+found' if part == 'system' else '/' + part + '/lost+found') + ' ' + rows['.']['selinux'])
    return fs, contexts


def verify_tables(release, inventory):
    for part in SIZES:
        expected = expected_metadata(inventory[part], part)
        for filename, rows in zip(('fs_config-' + part, 'file_context-' + part), expected):
            path = release / 'configs' / filename
            assert path.is_file() and not path.is_symlink()
            actual = path.read_text().splitlines()
            assert len(actual) == len(rows) and set(actual) == set(rows), ('Image metadata table differs from inventory', filename)


def verify_boot(path, row, model):
    expected, length, machine = BOOT_PINS[model]
    assert row['sha256'] == expected and row['size'] == length
    assert path.is_file() and not path.is_symlink() and path.stat().st_size == length and sha(path) == expected, ('B229 BOOT guard failed', model)
    boot = path.read_bytes()
    assert boot[:8] == b'ANDROID!' and boot.endswith(b'SEANDROIDENFORCE')
    fields = struct.unpack_from('<10I', boot, 8)
    page = fields[7]
    assert page == 2048 and fields[4] == 0
    kernel = boot[page:page + fields[0]]
    assert hashlib.sha256(kernel).hexdigest() == row['kernel_sha256']
    config = gzip.decompress(kernel[kernel.index(b'IKCFG_ST') + 8:kernel.index(b'IKCFG_ED')])
    assert hashlib.sha256(config).hexdigest() == row['config_sha256']
    assert ('CONFIG_' + machine + '=y\n').encode() in config
    assert b'CONFIG_PORTKIT_BOOT_UPTIME_OFFSET_SECONDS=1209600\n' in config
    assert b'CONFIG_KSU=y\n' not in config and b'CONFIG_ALWAYS_PERMISSIVE=y\n' not in config


def validate_candidate(kit, name, verify_source=True):
    """All source and immutable-parent guards; no filesystem mutations."""
    safe_candidate_name(name)
    kit = kit.resolve(strict=True)
    base = kit / 'workspace' / BASE_NAME
    release = kit / 'workspace' / name
    assert base.resolve(strict=True).parent == (kit / 'workspace').resolve(strict=True)
    assert release.resolve(strict=True).parent == (kit / 'workspace').resolve(strict=True)
    assert not release.is_symlink() and not base.is_symlink()
    for name in ('tree', 'configs', 'reference', 'images', 'payload', 'out'):
        directory = release / name
        assert directory.is_dir() and not directory.is_symlink() and directory.resolve().parent == release.resolve(), ('Unsafe candidate directory', name)
    marker = read_json(release / 'bluetooth-candidate-parent.json')
    assert marker['isolated_bluetooth_candidate'] is True and marker['base_release_sha256'] == BASE_SHA
    assert marker['patch_revision'] == REVISION and marker['source_device_partition_reads'] is False
    assert marker['frozen_parent_modified'] is False and Path(marker['base_source_directory']).resolve() == base.resolve()
    receipt = read_json(base / 'out/release.json')
    assert receipt['sha256'] == BASE_SHA and receipt['zip'] == BASE_ZIP
    signed_parent = base / 'out' / BASE_ZIP
    assert signed_parent.is_file() and not signed_parent.is_symlink()
    assert signed_parent.stat().st_size == receipt['size'] and sha(signed_parent) == BASE_SHA, 'Immutable B229 ZIP differs'
    baseline = read_json(base / 'build-manifest.json')
    assert set(baseline['payloads']) == set(SIZES) and set(baseline['boots']) == set(BOOT_PINS)
    assert baseline['payloads']['odm']['sha256'] == ODM_SHA and baseline['payloads']['odm']['compressed_sha256'] == ODM_COMPRESSED_SHA
    for field in ('userdata_included', 'protected_state_included', 'raw_snapshot_blocks_in_release'):
        assert baseline[field] is False
    assert baseline['profile']['id'] == 'custom-s947b-u14d'
    assert baseline['profile']['public_model'] == 'SM-S947B' and baseline['profile']['marketing_name'] == 'Galaxy S26+'
    assert baseline['profile']['uptime_offset_seconds'] == 1209600
    plan = read_json(release / 'bluetooth-restore-plan.json')
    assert plan['revision'] == REVISION and plan['base_release_sha256'] == BASE_SHA
    assert plan['user_or_device_state_payload'] is False and plan['boot_kernel_and_uptime_offset_unchanged'] is True
    assert plan['selinux_policy_unchanged'] is True and plan['fake_backend_or_crypto_success'] is False
    assert len(plan['files']) == 9 and {row['path'] for row in plan['files']} == ALLOWED_DELTA
    before = read_json(base / 'file-inventory.json')
    inventory = read_json(release / 'file-inventory.json')
    assert set(before) == set(inventory) == set(SIZES)
    changed = set()
    for part in SIZES:
        for relative in set(before[part]) | set(inventory[part]):
            if before[part].get(relative) != inventory[part].get(relative):
                changed.add(relative if part == 'system' else part + '/' + relative)
    assert changed == ALLOWED_DELTA and inventory['odm'] == before['odm'], ('Not the exact nine-file OS delta', sorted(changed))
    for row in plan['files']:
        part, relative = location(row['path'])
        old = before[part].get(relative)
        assert (old['sha256'] if old else None) == row['before'], row['path']
        actual = inventory[part][relative]
        assert actual['sha256'] == row['after'] and actual['size'] == row['size'], row['path']
        assert (actual['kind'], actual['uid'], actual['gid'], actual['mode'], actual['selinux']) == (
            stat.S_IFREG, row['uid'], row['gid'], row['mode'], row['selinux']), row['path']
        assert not actual.get('capability') and not actual.get('capability_hex')
    assert inventory['system']['system/lib64/libbluetooth_jni.so']['sha256'] == '0552f948eae808003c66e04d760153a490ee787823cf28506804934bd0aa7c0d'
    assert inventory['system']['system/lib64/libportkit_btstore.so']['sha256'] == 'f8f84453e625f846a4d19dd847dfd8f37a538e4660630d4a35030968b824f801'
    for relative, expected in plan['unchanged_guards'].items():
        part, rel = location(relative)
        assert inventory[part][rel]['sha256'] == before[part][rel]['sha256'] == expected
    review = read_json(release / 'bluetooth-tree-review.json')
    assert review['status'] == 'OS_TREE_DELTA_PASS_NOT_PACKAGED' and review['patch_revision'] == REVISION
    assert review['parent_release_sha256'] == BASE_SHA and set(review['changed_os_files']) == ALLOWED_DELTA
    assert review['odm_inventory_unchanged'] is True and review['boot_kernel_uptime_identity_unchanged'] is True
    for name in ('profile.json', 'identity-patches.json', 'kernel-patch.json', 'kernel-working-tree.patch', 'vrr-mode0-patch.json'):
        assert sha(release / name) == sha(base / name), ('Immutable identity/kernel/VRR metadata differs', name)
    for part in SIZES:
        for relative, row in before[part].items():
            if relative.endswith('build.prop'): assert inventory[part][relative] == row, ('Identity file changed', part, relative)
    for model, row in baseline['boots'].items(): verify_boot(base / 'payload' / ('boot-' + model + '.img'), row, model)
    for path, expected in ((base / 'images/odm.img', ODM_SHA), (base / 'payload/odm.new.dat.br', ODM_COMPRESSED_SHA)):
        assert path.is_file() and not path.is_symlink() and sha(path) == expected, ('B229 ODM guard failed', str(path))
    assert (base / 'images/odm.img').stat().st_size == SIZES['odm']
    verify_tables(release, inventory)
    if verify_source:
        assert os.name == 'posix' and os.geteuid() == 0, 'Linux root required to verify every source inode and SELinux label'
        for part in SIZES: verify_inventory(release / 'tree' / part, inventory[part], source_container=True)
        for name in ('data', 'metadata', 'efs', 'omr', 'cache', 'persist', 'mnt', 'proc', 'sys', 'dev', 'storage'):
            path = release / 'tree/system' / name
            if path.is_dir() and not path.is_symlink(): assert not list(path.iterdir()), ('Nonempty private/runtime placeholder', name)
    return kit, base, release, baseline, inventory, plan


def run(*args):
    print('RUN', str(args[0]), str(args[-1]), flush=True)
    subprocess.run(list(map(str, args)), check=True)


def verify_image(image, mount, rows):
    assert not os.path.ismount(mount) and not list(mount.iterdir()), str(mount)
    run('e2fsck', '-fn', image)
    run('mount', '-o', 'loop,ro,noload', image, mount)
    try: verify_inventory(mount, rows)
    finally: run('umount', mount)


def main(argv=None):
    if not __debug__: raise RuntimeError('Run without -O; mandatory build guards must remain enabled')
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--kit-root', type=Path, default=Path(__file__).resolve().parents[1])
    parser.add_argument('--candidate-name', default=CANDIDATE_NAME)
    parser.add_argument('--check-only', action='store_true')
    args = parser.parse_args(argv)
    safe_candidate_name(args.candidate_name)
    kit, base, release, baseline, inventory, plan = validate_candidate(args.kit_root, args.candidate_name)
    tools = kit / 'workspace/un1ca/out/tools/bin'
    for name in ('mkuserimg_mke2fs', 'mke2fs', 'e2fsdroid'):
        assert (tools / name).is_file() and os.access(tools / name, os.X_OK), ('Missing image tool', name)
    for name in ('mount', 'umount', 'e2fsck', 'cp'): assert shutil.which(name), ('Missing host tool', name)
    for part in SIZES:
        output = release / 'images' / (part + '.img')
        assert not output.exists() and not output.is_symlink(), 'Refuse to overwrite an existing image'
        mount = release / 'reference' / part
        assert mount.is_dir() and not mount.is_symlink() and not os.path.ismount(mount) and not list(mount.iterdir())
    for name in ('boot-SM-G965F.img', 'boot-SM-G965N.img', 'odm.new.dat.br'):
        output = release / 'payload' / name
        assert not output.exists() and not output.is_symlink(), 'Refuse to overwrite an existing payload'
    output = release / 'build-manifest.json'
    assert not output.exists() and not output.is_symlink(), 'Refuse to replace a completed manifest'
    assert shutil.disk_usage(release).free >= sum(SIZES.values()) + 2 * 1024**3, 'Insufficient free space for new images'
    if args.check_only:
        print('BLUETOOTH_V6_1_IMAGE_ALL_INPUT_GUARDS_PASS')
        return 0
    os.environ['PATH'] = str(tools) + os.pathsep + os.environ['PATH']
    payloads = {}
    for part in ('system', 'vendor'):
        image = release / 'images' / (part + '.img')
        fsuuid = str(uuid.uuid5(uuid.NAMESPACE_URL, 'portkit/' + release.name + '/filesystem/' + part))
        seed = str(uuid.uuid5(uuid.NAMESPACE_URL, 'portkit/' + release.name + '/dirhash/' + part))
        run(tools / 'mkuserimg_mke2fs', release / 'tree' / part, image, 'ext4', '/' if part == 'system' else '/' + part,
            str(SIZES[part]), '-j', '0', '-T', str(baseline['profile']['build_epoch']),
            '-C', release / 'configs' / ('fs_config-' + part), '-L', part,
            '-i', str(max(4096, len(inventory[part]) * 3)), '-M', '0', '-I', '256', '-U', fsuuid, '-S', seed,
            release / 'configs' / ('file_context-' + part))
        assert image.stat().st_size == SIZES[part], ('Wrong raw partition size', part)
        verify_image(image, release / 'reference' / part, inventory[part])
        payloads[part] = dict(size=SIZES[part], sha256=sha(image), uuid=fsuuid,
                              inode_metadata_verification='PASS', source='Rebuilt from the exact nine-file B229 OS delta')
        assert payloads[part]['sha256'] != baseline['payloads'][part]['sha256'], ('Changed OS partition unexpectedly equals B229', part)
        print('BLUETOOTH_CLEAN_IMAGE_VERIFIED', part, payloads[part]['sha256'], flush=True)
    run('cp', '--reflink=auto', base / 'images/odm.img', release / 'images/odm.img')
    run('cp', '--reflink=auto', base / 'payload/odm.new.dat.br', release / 'payload/odm.new.dat.br')
    assert sha(release / 'images/odm.img') == ODM_SHA and sha(release / 'payload/odm.new.dat.br') == ODM_COMPRESSED_SHA
    verify_image(release / 'images/odm.img', release / 'reference/odm', inventory['odm'])
    payloads['odm'] = copy.deepcopy(baseline['payloads']['odm'])
    payloads['odm']['source'] = 'Exact immutable B229 ODM image and compressed payload'
    for model, row in baseline['boots'].items():
        dest = release / 'payload' / ('boot-' + model + '.img')
        shutil.copyfile(base / 'payload' / dest.name, dest)
        verify_boot(dest, row, model)
    record = read_json(release / 'provenance.json')
    record.update(payloads=payloads, boots=copy.deepcopy(baseline['boots']), profile=copy.deepcopy(baseline['profile']),
                  ramdisk_sha256=baseline['ramdisk_sha256'], ramdisk_paths=baseline['ramdisk_paths'],
                  status='CLEAN_IMAGES_VERIFIED_NOT_FLASH_TESTED', revision='VRR0-BT6.1-CANDIDATE',
                  parent_release_sha256=BASE_SHA, file_inventory_sha256=sha(release / 'file-inventory.json'),
                  bluetooth_patch_revision=REVISION, bluetooth_changed_os_files=sorted(ALLOWED_DELTA),
                  bluetooth_runtime_gates=plan['runtime_gates'], bluetooth_runtime_qualification=plan['qualification'],
                  fresh_f_test='NOT_RUN', fresh_n_test='NOT_RUN', g965n_bluetooth_test='NOT_RUN',
                  bluetooth_audio_profiles='NOT_RUN', production_qualification='NOT_QUALIFIED',
                  runtime_qualification='Existing G965F in-place Bluetooth qualification only; this ZIP has not been fresh flashed',
                  userdata_included=False, protected_state_included=False, raw_snapshot_blocks_in_release=False,
                  build_recipe={'system_and_vendor_rebuilt': True, 'odm_and_both_boots_unchanged': True,
                                'build_script_sha256': sha(Path(__file__).resolve()),
                                'fs_config_and_file_context_verified': True, 'all_image_inodes_verified': True})
    (release / 'build-manifest.json').write_text(json.dumps(record, indent=2) + '\n')
    print('BLUETOOTH_V6_1_CLEAN_IMAGES_READY_NOT_FRESH_TESTED', flush=True)
    return 0


if __name__ == '__main__': raise SystemExit(main())
