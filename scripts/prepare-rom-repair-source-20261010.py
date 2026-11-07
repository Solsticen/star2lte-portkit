#!/usr/bin/env python3
"""Validate the sequential SIM A/B/C + ROM phase1-v3 source delta.

Default is read-only. --create-source stages a NEW isolated tree after every
guard; it does not build images/ZIPs or access a device. Source staging is
deferred until the root task has accepted runtime qualification.
"""
from pathlib import Path, PurePosixPath
import argparse
import copy
import hashlib
import importlib.util
import json
import os
import re
import shutil
import stat
import subprocess
import sys
import tarfile
import zipfile

sys.dont_write_bytecode = True
PARENT = 'custom-s947b-u14d-vrr0-bt6-1-20261009'
CANDIDATE = 'custom-s947b-u14d-vrr0-bt6-1-romrepair-20261010'
BUILDER_SHA = '7e10f4020123113be03fb1b4c7c13d41181ff694a86a6872f6c18bd1166b3caa'
PARENT_ZIP = 'PortKit_Custom_S947B_G965FN_U14D_VRR0_BT6_1_Android16-candidate-sign.zip'
PARENT_SHA = '262f5bffef5ad59334e695690608e8cef9f857178415b7732c5d788dcc5b3027'
INVENTORY_SHA = '284483fe15163f2b99cc99c2701e34676c27f3ef3c61b98e5cf81e9971b43b14'
MANIFEST_SHA = '094178a23f8b2713ac9f1b7380e96c7b9f3bcaf0c4ccebe9ca76c6de463c5400'
PLAN_PINS = {
    'phase-a': 'f84a5ea5b47a04c0a8c8a2bc53086e36b1b277f093090c468b0b6f268a03c7ca',
    'phase-b': 'ae16fada811161514473b91a24cb8ebed813583325da0715a04062b8598fec4b',
    'phase-c': '9d4517f2b8b0e8e337cc95536adf688360fc61d304ccbcd1bf25f8397c92a620',
    'phase1-v3': '63a25b8c6e9c30f491fe63630a49b06d6068c40164693c2533daa13f3813ab14',
}
PHASE1_ARCHIVE_SHA = 'b20e1b54320c6de52fdc5b45e93d8b909c288dd8ff9edba02e9f01962bb5e262'
F_BEFORE = 'f99b6abdc516453a95128c39b37916defb022586bbfaef50ddad47105a686045'
F_AFTER = '80fcdcb0ad5d7ca00c0f4d02af85815e18cce4098b423b7a17c1fb894020561b'
N_BEFORE = '6e237bf301eaa16719a2c28719db1bd72ef678e0d148cffd63f208016aa5e601'
N_AFTER = '1805e93b05e16f252e97ed2f7653c9e5f4e3cbe3aba6e91658dc2e37283c4a2e'
GID_EXCEPTIONS = {
    ('system', 'system/bin/unica_exynos9810_lte_migrate.sh'),
    ('system', 'system/bin/unica_exynos9810_post_setup_cleanup.sh'),
}
STAGE_COUNTS = {'phase-a': 7, 'phase-b': 2, 'phase-c': 3, 'phase1-v3': 79}


def sha(path):
    result = hashlib.sha256()
    with path.open('rb') as source:
        while value := source.read(8 * 1024 * 1024):
            result.update(value)
    return result.hexdigest()


def digest(data):
    return hashlib.sha256(data).hexdigest()


def require(condition, message):
    if not condition:
        raise RuntimeError(message)


def safe_raw_directory(path):
    require(path.is_dir() and not path.is_symlink(), 'Unsafe input directory: ' + str(path))
    resolved = path.resolve(strict=True)
    require(all(not parent.is_symlink() for parent in (path, *path.parents)),
            'Symlink in input ancestor: ' + str(path))
    return resolved


def safe_name(name):
    require(re.fullmatch(r'custom-s947b-u14d-vrr0-bt6-1-romrepair-[0-9]{8}(?:-[a-z0-9]+)?', name) is not None,
            'Candidate must be a new romrepair workspace name')
    return name


def key_for(row, helper):
    if 'partition' in row:
        part, rel = row['partition'], row['rel']
        require(part in helper.SIZES, 'Unknown partition')
        helper.safe_relative(rel)
        return part, rel
    return helper.location(row['path'])


def logical(key):
    part, rel = key
    return rel if part == 'system' else part + '/' + rel


def load_payloads(directory, plan, archive=False):
    expected = {row['payload'] for row in plan['files']}
    require(len(expected) == len(plan['files']), 'Duplicate payload names')
    contents = {}
    if archive:
        tarpath = directory / 'phase1-payload.tar.gz'
        require(tarpath.is_file() and not tarpath.is_symlink() and sha(tarpath) == PHASE1_ARCHIVE_SHA,
                'Pinned phase1 archive differs')
        with tarfile.open(tarpath, 'r:gz') as bundle:
            members = bundle.getmembers()
            require(len({m.name for m in members}) == len(members), 'Duplicate archive member')
            for member in members:
                require(member.isreg() and not member.issym() and not member.islnk(), 'Archive links/special inode prohibited')
                path = PurePosixPath(member.name)
                require(not path.is_absolute() and '..' not in path.parts and str(path) == member.name,
                        'Unsafe archive path')
                if member.name.startswith('payload/'):
                    name = member.name[len('payload/'):]
                    require('/' not in name and name in expected, 'Unplanned archive payload')
                    contents[name] = bundle.extractfile(member).read()
                else:
                    require(member.name in ('plan.json', 'install.sh', 'rollback.sh'), 'Unplanned archive member')
                    if member.name == 'plan.json':
                        require(bundle.extractfile(member).read() == (directory/'plan.json').read_bytes(),
                                'Archive plan mismatch')
    else:
        root = safe_raw_directory(directory / 'payload')
        for name in expected:
            require('/' not in name and '\\' not in name and name not in ('', '.', '..'), 'Unsafe payload name')
            path = root / name
            require(path.is_file() and not path.is_symlink() and path.resolve().parent == root,
                    'Unsafe payload file')
            contents[name] = path.read_bytes()
    require(set(contents) == expected, 'Incomplete payload set')
    for row in plan['files']:
        raw = contents[row['payload']]
        require(digest(raw) == row['after'] and len(raw) == row['size'], 'Payload hash/size mismatch')
    return contents


def verify_property_delta(before, after, key, old_value, new_value):
    old = (key + '=' + old_value + '\n').encode()
    new = (key + '=' + new_value + '\n').encode()
    require(before.count((key+'=').encode()) == before.count(old) == 1,
            'Property before not exact: ' + key)
    require(after == before.replace(old, new, 1), 'Unexpected property delta: ' + key)


def main(argv=None):
    require(__debug__, 'Mandatory pinned-helper assertions require execution without -O')
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--kit-root', type=Path, default=Path(__file__).resolve().parents[1])
    parser.add_argument('--inputs', type=Path, help='Owned folder with phase-a/b/c and phase1-v3 subdirectories')
    parser.add_argument('--candidate-name', default=CANDIDATE)
    parser.add_argument('--phase2', type=Path, help='Explicit optional vendor API plan folder; never auto-selected')
    parser.add_argument('--phase2-plan-sha256', help='Explicit accepted optional plan hash; required with --phase2')
    parser.add_argument('--create-source', action='store_true')
    args = parser.parse_args(argv)
    require(os.name == 'posix' and os.geteuid() == 0, 'Linux root required for full metadata validation')
    kit = safe_raw_directory(args.kit_root)
    workspace = safe_raw_directory(kit/'workspace')
    parent = safe_raw_directory(workspace/PARENT)
    new = workspace/safe_name(args.candidate_name)
    require(not new.exists() and not new.is_symlink(), 'Refuse to overwrite/resume a candidate')
    builder = kit/'scripts/build-bluetooth-v6-1-images.py'
    require(sha(builder) == BUILDER_SHA, 'Frozen BT builder changed')
    spec = importlib.util.spec_from_file_location('readonly_pinned_bt_checks', builder)
    helper = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(helper)
    # Includes B229 ZIP/boots/ODM/tree/table guards, then exact BT6.1 nine-file
    # delta and all labels/capabilities/symlinks. No builder entrypoint runs.
    _, _, checked_parent, _, inventory, _ = helper.validate_candidate(kit, PARENT)
    require(checked_parent == parent and sha(parent/'file-inventory.json') == INVENTORY_SHA,
            'BT6.1 authoritative inventory changed')
    require(sha(parent/'build-manifest.json') == MANIFEST_SHA, 'Parent manifest changed')
    manifest = helper.read_json(parent/'build-manifest.json')
    receipt = helper.read_json(parent/'out/release.json')
    signed = parent/'out'/PARENT_ZIP
    require(receipt['zip'] == PARENT_ZIP and receipt['sha256'] == PARENT_SHA,
            'Parent release boundary changed')
    require(signed.is_file() and not signed.is_symlink() and signed.stat().st_size == receipt['size']
            and sha(signed) == PARENT_SHA, 'Parent signed release changed')
    require(manifest['file_inventory_sha256'] == INVENTORY_SHA,
            'Parent manifest inventory linkage changed')
    require(manifest['profile']['physical_models'] == ['SM-G965F', 'SM-G965N']
            and manifest['profile']['hardware_properties_preserved'] is True,
            'Physical identity scope changed')
    require(all(manifest[x] is False for x in ('userdata_included', 'protected_state_included',
                                             'raw_snapshot_blocks_in_release')), 'State-bearing parent prohibited')
    inputs = safe_raw_directory(args.inputs or kit/'inspect/rom-fix-20261010/source-integration/inputs')
    staged = copy.deepcopy(inventory)
    updates, stage_rows, metadata_notes = {}, [], []
    original_framework = None
    for stage, expected_sha in PLAN_PINS.items():
        directory = safe_raw_directory(inputs/stage)
        planpath = directory/'plan.json'
        require(planpath.is_file() and not planpath.is_symlink() and sha(planpath) == expected_sha,
                'Plan pin changed: ' + stage)
        plan = helper.read_json(planpath)
        require(len(plan['files']) == STAGE_COUNTS[stage], 'Wrong stage mutation count')
        # Guards are evaluated against precisely this stage's BEFORE state.
        guards = plan.get('unchanged_guards', plan.get('guards', {}))
        for path, expected in guards.items():
            part, rel = helper.location(path)
            require(staged[part][rel]['sha256'] == expected, stage+' sequential guard failed: '+path)
        for path, expected in plan.get('unchanged_symlink_guards', {}).items():
            part, rel = helper.location(path)
            require(staged[part][rel]['kind'] == stat.S_IFLNK and staged[part][rel]['link'] == expected,
                    'IMS symlink guard failed')
        for path, expected in plan.get('existing_closure_inode_metadata', {}).items():
            part, rel = helper.location(path)
            require(staged[part][rel] == expected, 'IMS closure metadata changed: '+path)
        contents = load_payloads(directory, plan, archive=stage == 'phase1-v3')
        keys = set()
        for row in plan['files']:
            key = key_for(row, helper)
            require(key not in keys, 'Duplicate stage mutation')
            keys.add(key)
            part, rel = key
            before = staged[part][rel]
            require(before['kind'] == stat.S_IFREG and before['sha256'] == row['before'],
                    stage+' mutation BEFORE mismatch: '+logical(key))
            require(not before.get('capability') and not before.get('capability_hex'),
                    'Changed inode carries capabilities')
            metadata = tuple(before[k] for k in ('uid', 'gid', 'mode', 'selinux'))
            requested = tuple(row[k] for k in ('uid', 'gid', 'mode', 'selinux'))
            if metadata != requested:
                require(stage == 'phase1-v3' and key in GID_EXCEPTIONS
                        and metadata == (0, 2000, 0o755, 'u:object_r:system_file:s0')
                        and requested == (0, 0, 0o755, 'u:object_r:system_file:s0'),
                        'Unreviewed deployment/source metadata difference')
                metadata_notes.append(dict(path=logical(key), source_gid=2000, device_plan_gid=0,
                    policy='preserve authoritative source GID2000; bounded device installer GID0 difference'))
            raw = contents[row['payload']]
            if key == ('system', 'system/framework/framework.jar'):
                require(stage == 'phase1-v3' and plan['only_framework_dex_entry_changed'] == 'classes6.dex',
                        'Unreviewed framework change')
                original_framework = raw
                import io
                with zipfile.ZipFile(parent/'tree/system/system/framework/framework.jar') as oldjar, \
                        zipfile.ZipFile(io.BytesIO(raw)) as newjar:
                    require(oldjar.namelist() == newjar.namelist(), 'Framework entry set/order changed')
                    changed_entries = [n for n in oldjar.namelist() if oldjar.read(n) != newjar.read(n)]
                    require(changed_entries == ['classes6.dex'], 'Framework delta exceeds classes6')
            staged[part][rel].update(sha256=row['after'], size=row['size'])
            updates[key] = raw
        stage_rows.append(dict(stage=stage, plan_sha256=expected_sha, mutations=len(keys), guards=len(guards)))
    require(len(updates) == 90 and len(metadata_notes) == 2 and original_framework is not None,
            'Composed phase1 boundary differs')
    require(staged['odm'] == inventory['odm'], 'ODM changed')
    require(staged['system']['system/build.prop']['sha256'] == F_AFTER, 'Final F noril boundary differs')
    require(all((part, rel) == ('system', 'system/build.prop') or not rel.endswith('build.prop')
                for part, rel in updates), 'Unexpected property edit in phase1')
    require((args.phase2 is None) == (args.phase2_plan_sha256 is None), 'Optional phase2 needs both explicit inputs')
    phase2_value = None
    if args.phase2 is not None:
        require(re.fullmatch('[0-9a-f]{64}', args.phase2_plan_sha256) is not None, 'Invalid optional pin')
        directory = safe_raw_directory(args.phase2)
        require(sha(directory/'plan.json') == args.phase2_plan_sha256, 'Optional plan pin failed')
        plan = helper.read_json(directory/'plan.json')
        require(len(plan['files']) == 1, 'Only explicit single vendor API property delta allowed')
        row = plan['files'][0]
        key = key_for(row, helper)
        require(key == ('vendor', 'build.prop'), 'Optional phase2 has extra scope')
        for path, expected in plan.get('unchanged_guards', plan.get('guards', {})).items():
            part, rel = helper.location(path)
            require(staged[part][rel]['sha256'] == expected, 'Optional sequential guard failed')
        old = staged['vendor']['build.prop']
        require(row['before'] == old['sha256'], 'Optional vendor API before failed')
        require(tuple(old[k] for k in ('uid','gid','mode','selinux')) == tuple(row[k] for k in ('uid','gid','mode','selinux')),
                'Optional property metadata changed')
        phase2_value = load_payloads(directory, plan)[row['payload']]
        verify_property_delta((parent/'tree/vendor/build.prop').read_bytes(), phase2_value,
                              'ro.vendor.api_level', '33', '26')
        staged['vendor']['build.prop'].update(sha256=row['after'], size=row['size'])
        updates[key] = phase2_value
        stage_rows.append(dict(stage='optional-phase2-vendor-api', plan_sha256=args.phase2_plan_sha256,
                               mutations=1, guards=len(plan.get('guards', plan.get('unchanged_guards', {})))))

    # Common F images plus precisely eight physical N property payloads.
    # Commands remain identical; only content-specific SHA guards advance.
    nrows = copy.deepcopy(manifest['n_identity_patch'])
    variant, replacements = {}, {F_BEFORE: F_AFTER, N_BEFORE: N_AFTER}
    require(len(nrows) == 8, 'Physical N selector set changed')
    with zipfile.ZipFile(signed) as bundle:
        old_install = bundle.read('portkit/variant-n/install.sh')
        for row in nrows:
            part, rel = row['partition'], row['path']
            require(inventory[part][rel]['sha256'] == row['before'], 'Parent F selector guard failed')
            value = bundle.read('portkit/variant-n/'+row['payload'])
            require(digest(value) == row['after'], 'Parent N payload failed')
            if (part, rel) == ('system', 'system/build.prop'):
                require(row['before'] == F_BEFORE and row['after'] == N_BEFORE, 'F/N system boundary differs')
                changed = value.replace(b'ro.radio.noril=yes\n', b'ro.radio.noril=no\n')
                verify_property_delta(value, changed, 'ro.radio.noril', 'yes', 'no')
                value = changed
                require(digest(value) == N_AFTER and len(value) == 9872
                        and b'ro.factory.model=SM-G965N\n' in value, 'Final N system identity failed')
                row.update(before=F_AFTER, after=N_AFTER)
            if phase2_value is not None and (part, rel) == ('vendor', 'build.prop'):
                old_f, old_n = row['before'], row['after']
                changed = value.replace(b'ro.vendor.api_level=33\n', b'ro.vendor.api_level=26\n')
                verify_property_delta(value, changed, 'ro.vendor.api_level', '33', '26')
                value = changed
                row.update(before=digest(phase2_value), after=digest(value))
                replacements.update({old_f: row['before'], old_n: row['after']})
            require(staged[part][rel]['sha256'] == row['before'], 'Final F/N selector BEFORE guard failed')
            variant[row['payload']] = value
    ninstall = old_install
    for old, newhash in replacements.items():
        require(ninstall.count(old.encode()) == 1, 'N installer SHA guard occurrence changed')
        ninstall = ninstall.replace(old.encode(), newhash.encode(), 1)
    restored = ninstall
    for old, newhash in replacements.items():
        restored = restored.replace(newhash.encode(), old.encode(), 1)
    require(restored == old_install and len(ninstall) == len(old_install), 'N command flow changed')
    require(len(variant) == 8, 'N payload names collide')
    final_delta = [logical((part, rel)) for part in inventory for rel in inventory[part]
                   if inventory[part][rel] != staged[part][rel]]
    require(len(final_delta) == (91 if phase2_value else 90), 'Final delta count differs')
    summary = dict(status='ROM_REPAIR_SOURCE_GUARDS_PASS_NOT_CREATED', parent_source=str(parent),
        candidate_source=str(new), parent_release_sha256=PARENT_SHA, parent_inventory_sha256=INVENTORY_SHA,
        frozen_bt_builder_sha256=BUILDER_SHA, stages=stage_rows, changed_os_files=sorted(final_delta),
        source_metadata_policy='retain all authoritative rows; content sha256/size only',
        bounded_device_metadata_differences=metadata_notes, n_identity_patch=nrows,
        n_payload_count=8, n_other_payloads_unchanged=6 if phase2_value else 7,
        n_selector_command_flow_unchanged=True, optional_phase2_included=phase2_value is not None,
        both_physical_boots_unchanged=True, odm_unchanged=True, images_built=False,
        rom_packaged=False, phone_access=False, device_state_payload=False,
        source_created=False, runtime_qualification='root task pending; no production claim')
    if not args.create_source:
        print(json.dumps(summary, indent=2))
        return 0

    # All sequential source/payload/selector/metadata guards completed before
    # the first candidate mutation. Never resume a partially staged tree.
    keep = ('provenance.json','profile.json','identity-patches.json','compatibility-patches.json',
        'kernel-build.exit','kernel-patch.json','kernel-working-tree.patch','sgdisk.sha256','vrr-mode0-patch.json',
        'bluetooth-candidate-parent.json','bluetooth-restore-plan.json','bluetooth-tree-review.json',
        'bluetooth-source-metadata-normalization.json')
    require(all((parent/x).is_file() and not (parent/x).is_symlink() for x in keep), 'Missing provenance input')
    require(not new.exists() and not new.is_symlink(), 'Candidate race/overwrite guard failed')
    new.mkdir()
    for name in ('tree','configs','patches'):
        subprocess.run(['cp','-a','--reflink=auto',str(parent/name),str(new/name)], check=True)
    for name in keep:
        shutil.copyfile(parent/name, new/name)
    for name in ('reference','images','payload','out'):
        (new/name).mkdir()
    for part in helper.SIZES:
        (new/'reference'/part).mkdir()
        helper.verify_inventory(new/'tree'/part, inventory[part], source_container=True)
    for (part, rel), raw in updates.items():
        target = new/'tree'/part/rel
        require(target.is_file() and not target.is_symlink() and target.stat().st_nlink == 1
                and target.resolve().is_relative_to((new/'tree').resolve()), 'Unsafe target inode')
        metadata = inventory[part][rel]
        target.write_bytes(raw)
        os.chown(target, metadata['uid'], metadata['gid'])
        os.chmod(target, metadata['mode'])
        os.setxattr(target, 'security.selinux', metadata['selinux'].encode()+b'\0')
        require('security.capability' not in os.listxattr(target), 'Unexpected changed-file capabilities')
        output = new/'patches'/part/rel
        output.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(target, output)
    for part in helper.SIZES:
        helper.verify_inventory(new/'tree'/part, staged[part], source_container=True)
        fs, contexts = helper.expected_metadata(staged[part], part)
        (new/'configs'/('fs_config-'+part)).write_text('\n'.join(fs)+'\n')
        (new/'configs'/('file_context-'+part)).write_text('\n'.join(contexts)+'\n')
    (new/'file-inventory.json').write_text(json.dumps(staged, indent=2))
    helper.verify_tables(new, staged)
    vdir = new/'variant-n'
    vdir.mkdir()
    for name, value in variant.items():
        (vdir/name).write_bytes(value)
    (vdir/'install.sh').write_bytes(ninstall)
    (new/'n-identity-patch.json').write_text(json.dumps(nrows, indent=2))
    summary.update(status='ROM_REPAIR_SOURCE_STAGED_NOT_BUILT', source_created=True,
                   source_inventory_sha256=sha(new/'file-inventory.json'))
    # Source receipt contains no phone serial or owner state and makes no
    # stale image/release success claim. Existing plans stay in inspect only.
    (new/'source-manifest.json').write_text(json.dumps(summary, indent=2))
    shutil.copyfile(parent/'build-manifest.json', new/'parent-build-manifest.json')
    require(sha(parent/'file-inventory.json') == INVENTORY_SHA and sha(signed) == PARENT_SHA,
            'Immutable parent changed during staging')
    require(sha(builder) == BUILDER_SHA, 'Frozen builder changed during staging')
    print(json.dumps(summary, indent=2))
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
