"""Validate, or explicitly stage, the exact Phase A+B SIM OS delta.

Default execution is read-only. --create-source makes a new source candidate
only; it does not build images, package/flash a ROM, or access any phone.
The immutable BT6.1 and B229 candidates are never modified.
"""
from pathlib import Path
import argparse, copy, hashlib, importlib.util, json, os, shutil, stat, subprocess, zipfile

PARENT = 'custom-s947b-u14d-vrr0-bt6-1-20261009'
NEW = 'custom-s947b-u14d-vrr0-bt6-1-sim1-20261009'
PARENT_ZIP = 'PortKit_Custom_S947B_G965FN_U14D_VRR0_BT6_1_Android16-candidate-sign.zip'
PARENT_SHA = '262f5bffef5ad59334e695690608e8cef9f857178415b7732c5d788dcc5b3027'
PARENT_INVENTORY_SHA = '284483fe15163f2b99cc99c2701e34676c27f3ef3c61b98e5cf81e9971b43b14'
BUILDER_SHA = '7e10f4020123113be03fb1b4c7c13d41181ff694a86a6872f6c18bd1166b3caa'
PLAN_SHA = (
    'f84a5ea5b47a04c0a8c8a2bc53086e36b1b277f093090c468b0b6f268a03c7ca',
    'ae16fada811161514473b91a24cb8ebed813583325da0715a04062b8598fec4b',
)
ALLOWED = {
    'system/build.prop',
    'vendor/etc/init/init.baseband.rc',
    'vendor/etc/init/vendor.samsung.rilchip.slsi.rc',
    'vendor/etc/init/init.vendor.rilcommon.rc',
    'vendor/etc/vintf/manifest/vendor.samsung.hardware.radio_manifest_2_31.xml',
    'vendor/etc/vintf/manifest/vendor.samsung.hardware.sehradio_manifest_2_31.xml',
    'vendor/etc/vintf/manifest/vendor.samsung.hardware.radio.exclude.slsi.xml',
    'product/overlay/PhonefarmFrameworkOverlay.apk',
    'system/etc/permissions/portkit-phonefarm-unsupported.xml',
}
F_BEFORE = 'f99b6abdc516453a95128c39b37916defb022586bbfaef50ddad47105a686045'
F_AFTER = '80fcdcb0ad5d7ca00c0f4d02af85815e18cce4098b423b7a17c1fb894020561b'
N_BEFORE = '6e237bf301eaa16719a2c28719db1bd72ef678e0d148cffd63f208016aa5e601'
N_AFTER = '1805e93b05e16f252e97ed2f7653c9e5f4e3cbe3aba6e91658dc2e37283c4a2e'

def sha(path):
    d = hashlib.sha256()
    with path.open('rb') as f:
        while b := f.read(8 * 1024 * 1024): d.update(b)
    return d.hexdigest()

def digest(value): return hashlib.sha256(value).hexdigest()

def main(argv=None):
    if not __debug__: raise RuntimeError('Mandatory guards require execution without -O')
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--kit-root', type=Path, default=Path(__file__).resolve().parents[1])
    p.add_argument('--phase-a', required=True, type=Path, help='Directory containing the pinned Phase A plan.json and payload/')
    p.add_argument('--phase-b', required=True, type=Path, help='Directory containing the pinned Phase B plan.json and payload/')
    p.add_argument('--create-source', action='store_true', help='Explicitly create the new candidate; default is read-only')
    a = p.parse_args(argv)
    assert os.name == 'posix' and os.geteuid() == 0, 'Linux root required to verify exact OS metadata'
    k = a.kit_root.resolve(strict=True)
    parent, new = k / 'workspace' / PARENT, k / 'workspace' / NEW
    assert parent.resolve(strict=True).parent == (k / 'workspace').resolve(strict=True) and not parent.is_symlink()
    assert new.parent.resolve(strict=True) == (k / 'workspace').resolve(strict=True)
    assert not new.exists() and not new.is_symlink(), 'Refuse to overwrite or resume an existing candidate'
    builder_path = k / 'scripts/build-bluetooth-v6-1-images.py'
    assert sha(builder_path) == BUILDER_SHA, 'Reviewed BT image helper changed'
    spec = importlib.util.spec_from_file_location('pinned_bt_image_checks', builder_path)
    b = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(b)
    # This validates the entire immutable B229 -> BT6.1 source delta, metadata
    # and source hash inventory before using any shared metadata helper.
    _, _, checked_parent, _, inventory, _ = b.validate_candidate(k, PARENT)
    assert checked_parent == parent and sha(parent / 'file-inventory.json') == PARENT_INVENTORY_SHA
    receipt = b.read_json(parent / 'out/release.json')
    assert receipt['zip'] == PARENT_ZIP and receipt['sha256'] == PARENT_SHA
    signed = parent / 'out' / PARENT_ZIP
    assert signed.is_file() and not signed.is_symlink() and signed.stat().st_size == receipt['size'] and sha(signed) == PARENT_SHA
    manifest = b.read_json(parent / 'build-manifest.json')
    assert manifest['file_inventory_sha256'] == PARENT_INVENTORY_SHA
    assert manifest['profile']['uptime_offset_seconds'] == 1209600
    assert all(manifest[x] is False for x in ('userdata_included','protected_state_included','raw_snapshot_blocks_in_release'))

    plans, rows, protected = [], {}, {}
    sources = [a.phase_a.resolve(strict=True), a.phase_b.resolve(strict=True)]
    for directory, expected in zip(sources, PLAN_SHA):
        assert not directory.is_symlink() and sha(directory / 'plan.json') == expected, 'Pinned SIM plan changed'
        plan = b.read_json(directory / 'plan.json')
        plans.append(plan)
        payload_root = (directory / 'payload').resolve(strict=True)
        for row in plan['files']:
            assert row['path'] not in rows and row['path'] in ALLOWED
            part, rel = b.location(row['path'])
            old = inventory[part][rel]
            assert (old['kind'], old['uid'], old['gid'], old['mode'], old['selinux']) == (
                stat.S_IFREG, row['uid'], row['gid'], row['mode'], row['selinux'])
            assert old['sha256'] == row['before'] and not old.get('capability') and not old.get('capability_hex')
            payload = payload_root / row['payload']
            assert payload.resolve().parent == payload_root and payload.is_file() and not payload.is_symlink()
            assert sha(payload) == row['after'] and payload.stat().st_size == row['size']
            target = parent / 'tree' / part / rel
            assert target.is_file() and not target.is_symlink() and target.stat().st_nlink == 1
            assert sha(target) == row['before']
            rows[row['path']] = (row, part, rel, payload)
    assert set(rows) == ALLOWED and len(rows) == 9
    assert plans[0]['radio_cp_partition_write'] is False and plans[0]['efs_nv_calibration_payload'] is False
    assert plans[0]['boot_kernel_unchanged'] is True and plans[0]['selinux_policy_unchanged'] is True
    assert plans[1]['ims_unsupported'] is True and plans[1]['no_5g_or_esim_added'] is True
    for plan in plans:
        for path, value in plan['unchanged_guards'].items():
            if path in rows:
                row = rows[path][0]
                # Sequential device guards include Phase A's after hashes and
                # Phase B's before hashes. Validate these as staged boundaries,
                # not as simultaneous immutable-parent expectations.
                assert value in (row['before'], row['after']), path
            else:
                assert path not in protected or protected[path] == value
                protected[path] = value
    for path, value in protected.items():
        part, rel = b.location(path)
        assert inventory[part][rel]['sha256'] == value and sha(parent / 'tree' / part / rel) == value, path

    updated = copy.deepcopy(inventory)
    for row, part, rel, _ in rows.values():
        # Keep the entire authoritative metadata row, including capability
        # representation; only regular-file content hash and size can change.
        updated[part][rel].update(sha256=row['after'], size=row['size'])
    delta = {rel if part == 'system' else part+'/'+rel
             for part in inventory for rel in inventory[part]
             if inventory[part][rel] != updated[part][rel]}
    assert delta == ALLOWED and updated['odm'] == inventory['odm']

    # N uses a physical property selector after common F images are flashed.
    # Reuse all eight pinned N payloads; modify ONLY noril in the system one.
    nrows = copy.deepcopy(manifest['n_identity_patch'])
    variant = {}
    with zipfile.ZipFile(signed) as z:
        for row in nrows:
            assert inventory[row['partition']][row['path']]['sha256'] == row['before']
            name = 'portkit/variant-n/' + row['payload']
            value = z.read(name)
            assert digest(value) == row['after']
            if (row['partition'], row['path']) == ('system', 'system/build.prop'):
                assert row['before'] == F_BEFORE and row['after'] == N_BEFORE
                assert value.count(b'ro.radio.noril=yes\n') == value.count(b'ro.radio.noril=') == 1
                value = value.replace(b'ro.radio.noril=yes\n', b'ro.radio.noril=no\n')
                assert digest(value) == N_AFTER and len(value) == 9872
                assert value.count(b'ro.factory.model=SM-G965N\n') == 1
                row.update(before=F_AFTER, after=N_AFTER)
            assert updated[row['partition']][row['path']]['sha256'] == row['before']
            variant[row['payload']] = value
        old_install = z.read('portkit/variant-n/install.sh')
    assert len(nrows) == 8 and len(variant) == 8
    ninstall = old_install
    for old, newhash in ((F_BEFORE, F_AFTER), (N_BEFORE, N_AFTER)):
        assert ninstall.count(old.encode()) == 1
        ninstall = ninstall.replace(old.encode(), newhash.encode())
    assert len(old_install) == len(ninstall)
    assert F_BEFORE.encode() not in ninstall and N_BEFORE.encode() not in ninstall
    # Preserve the command flow exactly: only its two SHA guards change.
    assert ninstall.replace(F_AFTER.encode(), F_BEFORE.encode()).replace(N_AFTER.encode(), N_BEFORE.encode()) == old_install
    summary = dict(status='SIM_SOURCE_INPUTS_AND_N_SELECTOR_GUARDS_PASS_NOT_CREATED',
        parent_source=str(parent), new_source=str(new), parent_release_sha256=PARENT_SHA,
        parent_file_inventory_sha256=PARENT_INVENTORY_SHA, changed_os_files=sorted(delta),
        n_system_build_prop_before=F_AFTER, n_system_build_prop_after=N_AFTER,
        n_other_payloads_unchanged=7, n_selector_command_flow_unchanged=True,
        both_boots_and_odm_unchanged=True, images_built=False, rom_packaged=False,
        phone_access=False, device_state_payload=False, radio_partition_write=False,
        ims_unsupported=True, g965n_sim_runtime='NOT_RUN', fresh_f_n_runtime='NOT_RUN')
    if not a.create_source:
        print(json.dumps(summary, indent=2))
        return 0

    copy_files = ('provenance.json','profile.json','identity-patches.json','compatibility-patches.json',
        'kernel-build.exit','kernel-patch.json','kernel-working-tree.patch','sgdisk.sha256','vrr-mode0-patch.json',
        'bluetooth-candidate-parent.json','bluetooth-restore-plan.json','bluetooth-tree-review.json',
        'bluetooth-source-metadata-normalization.json')
    assert all((parent / x).is_file() and not (parent / x).is_symlink() for x in copy_files)
    assert not new.exists() and not new.is_symlink()
    new.mkdir()
    for name in ('tree','configs','patches'):
        subprocess.run(['cp','-a','--reflink=auto',str(parent/name),str(new/name)], check=True)
    for name in copy_files: shutil.copyfile(parent/name, new/name)
    for name in ('reference','images','payload','out'): (new/name).mkdir()
    for part in b.SIZES: (new/'reference'/part).mkdir()
    (new/'out/bootstrap').mkdir()
    shutil.copyfile(parent/'out/bootstrap/sgdisk-static',new/'out/bootstrap/sgdisk-static')
    for part in b.SIZES: b.verify_inventory(new/'tree'/part, inventory[part], source_container=True)
    for row, part, rel, payload in rows.values():
        target = new/'tree'/part/rel
        assert target.parent.resolve().is_relative_to((new/'tree').resolve())
        assert not target.is_symlink() and target.stat().st_nlink == 1
        target.write_bytes(payload.read_bytes())
        old = inventory[part][rel]
        os.chown(target,old['uid'],old['gid'])
        os.chmod(target,old['mode'])
        os.setxattr(target,'security.selinux',old['selinux'].encode()+b'\0')
        assert 'security.capability' not in os.listxattr(target), row['path']
        patch_copy = new/'patches'/part/rel
        patch_copy.parent.mkdir(parents=True,exist_ok=True)
        shutil.copyfile(target,patch_copy)
    for part in b.SIZES: b.verify_inventory(new/'tree'/part, updated[part], source_container=True)
    for part in ('system','vendor'):
        fs, contexts = b.expected_metadata(updated[part],part)
        (new/'configs'/('fs_config-'+part)).write_text('\n'.join(fs)+'\n')
        (new/'configs'/('file_context-'+part)).write_text('\n'.join(contexts)+'\n')
    (new/'file-inventory.json').write_text(json.dumps(updated,indent=2))
    b.verify_tables(new,updated)
    vdir = new/'variant-n'
    vdir.mkdir()
    for name, content in variant.items(): (vdir/name).write_bytes(content)
    (vdir/'install.sh').write_bytes(ninstall)
    (new/'n-identity-patch.json').write_text(json.dumps(nrows,indent=2))
    (new/'sim-phase-a-plan.json').write_bytes((sources[0]/'plan.json').read_bytes())
    (new/'sim-phase-b-plan.json').write_bytes((sources[1]/'plan.json').read_bytes())
    summary['status'] = 'SIM_SOURCE_NINE_OS_DELTAS_AND_N_SELECTORS_STAGED_NOT_BUILT'
    summary['file_inventory_sha256'] = sha(new/'file-inventory.json')
    (new/'sim-candidate-parent.json').write_text(json.dumps(summary,indent=2))
    (new/'sim-tree-review.json').write_text(json.dumps(summary,indent=2))
    prov = b.read_json(new/'provenance.json')
    prov.update(revision='VRR0-BT61-SIM1-SOURCE-CANDIDATE',sim_restore=summary)
    (new/'provenance.json').write_text(json.dumps(prov,indent=2))
    # Prove both source parents remain byte-identical after source staging.
    assert sha(parent/'file-inventory.json') == PARENT_INVENTORY_SHA and sha(signed) == PARENT_SHA
    print(json.dumps(summary,indent=2))
    return 0

if __name__ == '__main__': raise SystemExit(main())
