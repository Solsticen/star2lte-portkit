"""Package a new Bluetooth V6.1 candidate using the exact B229 installer flow.

Fresh F/N validation remains NOT_RUN for this ZIP. The immutable B229 release,
its installer, BOOT files, ODM, and identity selectors are never overwritten.
Only the existing installer-owned key validation JAR is included; disposable
Bluetooth apps, test servers, soak logs, wrapped keys, and phone state are not.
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
import subprocess
import zipfile


def load_builder():
    source = Path(__file__).with_name('build-bluetooth-v6-1-images.py')
    spec = importlib.util.spec_from_file_location('bluetooth_candidate_images', source)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


B = load_builder()
RELEASE_STEM = 'PortKit_Custom_S947B_G965FN_U14D_VRR0_BT6_1_Android16-candidate'
SIGNED_NAME = RELEASE_STEM + '-sign.zip'
UPDATER_SHA = '5a2706c9825558f91f45b4db5dc0cd9a82971128cadfad7cceed6153eb5d1d45'
LAYOUT_SHA = '559e4ebc2fea520f897cf0382bbedd1b7e64d58b819c20c1b52e4b1b43a17631'
OWNED_PROBE_SHA = 'c933d1d66e4df0cd661974605037ca6832a5285cde16c1f5787defaaa09b7365'
INSTALLER_NAMES = {
    'portkit/preflight.sh', 'portkit/prepare-layout.sh', 'portkit/sgdisk.sha256',
    'portkit/stage-check.sh', 'portkit/stage-fresh.sh', 'portkit/key-persistence-probe.jar',
    'portkit/variant-n/install.sh', 'portkit/variant-n/odm__etc__build.prop',
    'portkit/variant-n/system__odm__etc__build.prop', 'portkit/variant-n/system__product__etc__build.prop',
    'portkit/variant-n/system__system__build.prop', 'portkit/variant-n/system__system__system_ext__etc__build.prop',
    'portkit/variant-n/vendor__build.prop', 'portkit/variant-n/vendor__odm_dlkm__etc__build.prop',
    'portkit/variant-n/vendor__vendor_dlkm__etc__build.prop',
}
PAYLOAD_NAMES = {'boot-' + model + '.img' for model in B.BOOT_PINS} | {
    part + '.' + suffix for part in B.SIZES for suffix in ('new.dat.br', 'patch.dat', 'transfer.list')}
META_NAMES = {'META-INF/com/google/android/update-binary', 'META-INF/com/google/android/updater-script'}
RELEASE_NAMES = INSTALLER_NAMES | PAYLOAD_NAMES | META_NAMES | {'portkit/build-manifest.json', 'portkit/verify-raw.sh'}


def verify_compressed(path, expected_sha, expected_size):
    """Hash the full decompressed stream; a successful encoder alone is insufficient."""
    process = subprocess.Popen(['brotli', '-d', '-c', str(path)], stdout=subprocess.PIPE)
    digest, length = hashlib.sha256(), 0
    try:
        while block := process.stdout.read(8 * 1024 * 1024):
            digest.update(block)
            length += len(block)
        process.stdout.close()
        assert process.wait() == 0, ('Brotli decode failed', str(path))
    except BaseException:
        if process.poll() is None: process.kill()
        process.wait()
        raise
    assert digest.hexdigest() == expected_sha and length == expected_size, ('Compressed image does not reproduce verified raw image', str(path))


def raw_verifier(manifest):
    lines = ['#!/sbin/sh', 'set -eu', 'B=/dev/block/platform/11120000.ufs/by-name']
    for part, row in manifest['payloads'].items():
        lines.append(f'[ "$(sha256sum "$B/{part.upper()}" | cut -d " " -f1)" = {row["sha256"]} ]')
    lines.append('case "$(getprop ro.boot.em.model)" in')
    for model, row in manifest['boots'].items():
        lines.append(f'{model}) [ "$(head -c {row["size"]} "$B/BOOT" | sha256sum | cut -d " " -f1)" = {row["sha256"]} ] ;;')
    lines.extend(['*) exit 1 ;;', 'esac', 'echo PHYSICAL_OS_AND_BOOT_HASH_PASS'])
    return ('\n'.join(lines) + '\n').encode()


def qualification(plan):
    """Runtime claims are evidence provided by the reviewed patch, never inferred here."""
    return {
        'in_place_g965f': copy.deepcopy(plan['qualification']['G965F']),
        'runtime_gates': copy.deepcopy(plan['runtime_gates']),
        'fresh_f_test': 'NOT_RUN', 'fresh_n_test': 'NOT_RUN', 'g965n_bluetooth_test': 'NOT_RUN',
        'fresh_default_test': 'NOT_RUN', 'bluetooth_audio_profiles': 'NOT_RUN',
        'sustained_phonefarm_load': 'NOT_RUN', 'production_qualification': 'NOT_QUALIFIED',
        'scope': 'Existing G965F Bluetooth repair evidence; this candidate ZIP has not been fresh flashed',
        'limits': [
            'G965N backend and fresh installs have not been tested with this ZIP',
            'A2DP/headset audio, BLE peripherals, and LE Audio are not qualified by RFCOMM echo',
            'Existing USB transport disconnect issue is not resolved by this Bluetooth patch',
            'Existing kernel fs-verity/cpuset gaps remain outside this Bluetooth change',
            'No Google Play certification or Play Integrity pass is claimed',
        ],
    }


def parent_installer(base, baseline, inventory):
    """Extract only pinned installer code; retain the exact physical N property patch."""
    data = {}
    with zipfile.ZipFile(base / 'out' / B.BASE_ZIP) as archive:
        names = archive.namelist()
        assert len(names) == len(set(names))
        assert set(names) == RELEASE_NAMES | {'META-INF/com/android/otacert'}, 'Unexpected B229 ZIP inventory'
        for name in INSTALLER_NAMES | META_NAMES:
            data[name] = archive.read(name)
    assert hashlib.sha256(data['META-INF/com/google/android/update-binary']).hexdigest() == UPDATER_SHA
    assert hashlib.sha256(data['portkit/key-persistence-probe.jar']).hexdigest() == OWNED_PROBE_SHA == baseline['owned_key_probe_sha256']
    assert data['portkit/sgdisk.sha256'].decode().strip() == LAYOUT_SHA == baseline['layout_helper_sha256']
    assert B.sha(base / 'out/bootstrap/sgdisk-static') == LAYOUT_SHA
    for row in baseline['n_identity_patch']:
        assert inventory[row['partition']][row['path']]['sha256'] == row['before'], ('N property selector no longer matches common images', row['path'])
        name = 'portkit/variant-n/' + row['payload']
        assert hashlib.sha256(data[name]).hexdigest() == row['after'], row['path']
    assert {name for name in data if name.startswith('portkit/variant-n/') and name != 'portkit/variant-n/install.sh'} == {
        'portkit/variant-n/' + row['payload'] for row in baseline['n_identity_patch']}
    # Preserve every installer command. These substitutions change UI text and
    # the release basename in the already validated fresh staging check only.
    old = 'PortKit custom SM-S947B / U14D - actual G965F/N hardware - FRESH DATA'
    updater = data['META-INF/com/google/android/updater-script'].decode()
    assert updater.count(old) == 1
    data['META-INF/com/google/android/updater-script'] = updater.replace(
        old, 'PortKit Bluetooth V6.1 candidate / SM-S947B / U14D - actual G965F/N - FRESH DATA').encode()
    stage = data['portkit/stage-check.sh'].decode()
    assert stage.count('/data/media/0/' + B.BASE_ZIP) == 1
    data['portkit/stage-check.sh'] = stage.replace('/data/media/0/' + B.BASE_ZIP, '/data/media/0/' + SIGNED_NAME).encode()
    assert all(B.BASE_ZIP.encode() not in value for value in data.values())
    return data


def deployment_source(base):
    source = (base / 'out/Deploy-Universal.py').read_text()
    old_pin = 'EXPECTED_RELEASE_SHA256 = ' + repr(B.BASE_SHA)
    assert source.count(old_pin) == 1
    assert source.count("ZIP_NAME='" + B.BASE_ZIP + "'") == 1
    assert ('/data/media/0/' + B.BASE_ZIP) in source
    compile(source, str(base / 'out/Deploy-Universal.py'), 'exec')
    return source


def main(argv=None):
    if not __debug__: raise RuntimeError('Run without -O; mandatory package guards must remain enabled')
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--kit-root', type=Path, default=Path(__file__).resolve().parents[1])
    parser.add_argument('--candidate-name', default=B.CANDIDATE_NAME)
    parser.add_argument('--check-only', action='store_true')
    args = parser.parse_args(argv)
    B.safe_candidate_name(args.candidate_name)
    kit, base, release, baseline, inventory, staged_plan = B.validate_candidate(args.kit_root, args.candidate_name)
    manifest = B.read_json(release / 'build-manifest.json')
    assert manifest['status'] == 'CLEAN_IMAGES_VERIFIED_NOT_FLASH_TESTED'
    assert manifest['parent_release_sha256'] == B.BASE_SHA and manifest['bluetooth_patch_revision'] == B.REVISION
    assert set(manifest['bluetooth_changed_os_files']) == B.ALLOWED_DELTA and manifest['file_inventory_sha256'] == B.sha(release / 'file-inventory.json')
    assert manifest['build_recipe']['system_and_vendor_rebuilt'] is True
    assert manifest['build_recipe']['odm_and_both_boots_unchanged'] is True
    assert manifest['build_recipe']['all_image_inodes_verified'] is True
    assert manifest['profile'] == baseline['profile'] and manifest['boots'] == baseline['boots']
    assert set(manifest['payloads']) == set(B.SIZES)
    assert all(manifest[field] is False for field in ('userdata_included', 'protected_state_included', 'raw_snapshot_blocks_in_release'))
    # Qualification can be updated after a soak without replacing source code.
    # Every executable payload and unchanged guard must remain identical.
    plan = B.read_json(kit / 'patches/bluetooth-restore-v6-1/plan.json')
    for field in ('revision', 'base_release_sha256', 'files', 'unchanged_guards', 'storage_build'):
        assert plan[field] == staged_plan[field], ('Patch changed after staging', field)
    assert plan['user_or_device_state_payload'] is False and plan['fake_backend_or_crypto_success'] is False
    assert plan['qualification']['G965N'] == 'NOT_RUN'
    assert plan['fresh_flash_test'] == 'NOT_RUN' and plan['fresh_default_test'] == 'NOT_RUN'
    payload = release / 'payload'
    out = release / 'out'
    assert out.is_dir() and payload.is_dir() and not out.is_symlink() and not payload.is_symlink()
    assert {path.name for path in payload.iterdir()} == {'odm.new.dat.br', 'boot-SM-G965F.img', 'boot-SM-G965N.img'}, 'Unexpected pre-package payload or previous package attempt'
    for part, row in manifest['payloads'].items():
        image = release / 'images' / (part + '.img')
        assert image.is_file() and not image.is_symlink() and image.stat().st_size == row['size'] == B.SIZES[part]
        assert B.sha(image) == row['sha256'] and row['inode_metadata_verification'] == 'PASS', ('Verified raw image changed', part)
    assert manifest['payloads']['odm']['sha256'] == B.ODM_SHA
    for part in ('system', 'vendor'):
        assert manifest['payloads'][part]['sha256'] != baseline['payloads'][part]['sha256'], ('Do not reuse B229 image for a changed partition', part)
    assert B.sha(payload / 'odm.new.dat.br') == B.ODM_COMPRESSED_SHA
    for model, row in manifest['boots'].items(): B.verify_boot(payload / ('boot-' + model + '.img'), row, model)
    data = parent_installer(base, baseline, inventory)
    deploy = deployment_source(base)
    assert B.sha(out / 'bootstrap/sgdisk-static') == LAYOUT_SHA
    for name in (RELEASE_STEM + '-unsigned.zip', SIGNED_NAME, SIGNED_NAME + '.sha256', 'release.json', 'build-manifest.json', 'Deploy-Universal.py', 'QUALIFICATION.md'):
        output = out / name
        assert not output.exists() and not output.is_symlink(), ('Refuse to overwrite release artifact', name)
    for name in ('brotli',): assert shutil.which(name), ('Missing host tool', name)
    brotli_version = subprocess.check_output(['brotli', '--version'], text=True).strip()
    assert re.search(r'\b1\.2\.0\b', brotli_version), ('Pinned Brotli version differs', brotli_version)
    signer = kit / 'workspace/un1ca/out/tools/bin/signapk'
    assert signer.is_file() and os.access(signer, os.X_OK)
    for name in ('portkit_ota.x509.pem', 'portkit_ota.pk8'):
        assert (kit / 'private/ota' / name).is_file(), 'Existing OTA signing material is required'
    assert shutil.disk_usage(release).free >= 14 * 1024**3, 'Insufficient space for compressed payloads and both ZIPs'
    spec = importlib.util.spec_from_file_location('portkit_zip_signature', kit / 'tools/portkit.py')
    signature = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(signature)
    if args.check_only:
        print('BLUETOOTH_V6_1_PACKAGE_ALL_INPUT_GUARDS_PASS_NOT_FLASHED')
        return 0
    for part in ('system', 'vendor'):
        dest = payload / (part + '.new.dat.br')
        encoder = subprocess.Popen(['brotli', '-q', '4', '-w', '22', '-o', str(dest)], stdin=subprocess.PIPE)
        try:
            with (release / 'images' / (part + '.img')).open('rb') as source: shutil.copyfileobj(source, encoder.stdin, 65536)
            encoder.stdin.close()
            assert encoder.wait() == 0, ('Brotli encode failed', part)
        except BaseException:
            if encoder.poll() is None: encoder.kill()
            encoder.wait()
            raise
    for part, row in manifest['payloads'].items():
        compressed = payload / (part + '.new.dat.br')
        verify_compressed(compressed, row['sha256'], row['size'])
        row.update(compressed_sha256=B.sha(compressed), compressed_size=compressed.stat().st_size)
        blocks = row['size'] // 4096
        (payload / (part + '.transfer.list')).write_text(f'4\n{blocks}\n0\n0\nnew 2,0,{blocks}\n')
        (payload / (part + '.patch.dat')).write_bytes(b'')
        print('BLUETOOTH_PAYLOAD_READY', part, row['compressed_size'], flush=True)
    assert {path.name for path in payload.iterdir()} == PAYLOAD_NAMES
    qualified = qualification(plan)
    manifest.update(n_identity_patch=copy.deepcopy(baseline['n_identity_patch']), layout_helper_sha256=LAYOUT_SHA,
                    owned_key_probe_sha256=OWNED_PROBE_SHA, installer=copy.deepcopy(baseline['installer']),
                    brotli=copy.deepcopy(baseline['brotli']), bluetooth_runtime_gates=copy.deepcopy(plan['runtime_gates']),
                    bluetooth_runtime_qualification=copy.deepcopy(plan['qualification']), candidate_qualification=qualified,
                    packaging_recipe={'script_sha256': B.sha(Path(__file__).resolve()),
                                      'installer_source_release_sha256': B.BASE_SHA,
                                      'installer_and_n_selectors_preserved': True,
                                      'all_compressed_images_decompressed_hash_verified': True,
                                      'no_phone_private_state_or_disposable_bluetooth_probes': True})
    manifest['bluetooth_runtime'] = copy.deepcopy(plan['qualification'])
    if 'bluetooth_restore' in manifest:
        manifest['bluetooth_restore']['qualification'] = copy.deepcopy(plan['qualification'])
    data['portkit/verify-raw.sh'] = raw_verifier(manifest)
    data['portkit/build-manifest.json'] = (json.dumps(manifest, indent=2) + '\n').encode()
    (release / 'build-manifest.json').write_bytes(data['portkit/build-manifest.json'])
    unsigned, signed = out / (RELEASE_STEM + '-unsigned.zip'), out / SIGNED_NAME
    with zipfile.ZipFile(unsigned, 'x', compression=zipfile.ZIP_STORED, allowZip64=True) as archive:
        for name in sorted(data): archive.writestr(name, data[name])
        for name in sorted(PAYLOAD_NAMES): archive.write(payload / name, name)
    subprocess.run([str(signer), '-w', str(kit / 'private/ota/portkit_ota.x509.pem'),
                    str(kit / 'private/ota/portkit_ota.pk8'), str(unsigned), str(signed)], check=True)
    with zipfile.ZipFile(signed) as archive:
        names = archive.namelist()
        assert len(names) == len(set(names)) and set(names) == RELEASE_NAMES | {'META-INF/com/android/otacert'}
        for name in names:
            path = PurePosixPath(name)
            assert not path.is_absolute() and '..' not in path.parts and '\\' not in name
        assert archive.testzip() is None
        signature.verify_zip_signature(signed, names, archive)
        for name, expected in data.items(): assert archive.read(name) == expected, ('Installer/manifest changed in signing', name)
        for name in PAYLOAD_NAMES:
            digest = hashlib.sha256()
            with archive.open(name) as source:
                while block := source.read(8 * 1024 * 1024): digest.update(block)
            assert digest.hexdigest() == B.sha(payload / name), ('ZIP payload differs', name)
    receipt = dict(zip=SIGNED_NAME, size=signed.stat().st_size, sha256=B.sha(signed), whole_file_signature='PASS',
                   zip_crc='PASS', parent_release_sha256=B.BASE_SHA, bluetooth_revision=B.REVISION,
                   fresh_f_test='NOT_RUN', fresh_n_test='NOT_RUN', g965n_bluetooth_test='NOT_RUN',
                   bluetooth_audio_profiles='NOT_RUN', production_qualification='NOT_QUALIFIED',
                   qualification=qualified, raw_snapshot_blocks_in_release=False, userdata_included=False,
                   protected_state_included=False, large_zip_transport='ADB native updater bootstrap',
                   clean_full_un1ca_source_rebuild=False, publication_status='CANDIDATE_BUILD_ONLY_NOT_FRESH_QUALIFIED')
    old_pin = 'EXPECTED_RELEASE_SHA256 = ' + repr(B.BASE_SHA)
    deploy = deploy.replace(old_pin, 'EXPECTED_RELEASE_SHA256 = ' + repr(receipt['sha256'])).replace(B.BASE_ZIP, SIGNED_NAME)
    assert B.BASE_SHA not in deploy and B.BASE_ZIP not in deploy
    assert deploy.count('EXPECTED_RELEASE_SHA256 = ' + repr(receipt['sha256'])) == 1
    compile(deploy, str(out / 'Deploy-Universal.py'), 'exec')
    (out / 'Deploy-Universal.py').write_text(deploy)
    (out / 'release.json').write_text(json.dumps(receipt, indent=2) + '\n')
    (out / (SIGNED_NAME + '.sha256')).write_text(receipt['sha256'] + '  ' + SIGNED_NAME + '\n')
    shutil.copyfile(release / 'build-manifest.json', out / 'build-manifest.json')
    lines = ['# Bluetooth V6.1 candidate qualification', '',
             'This is a new candidate ZIP. It has not been fresh flashed on G965F or G965N.', '',
             '- SYSTEM and VENDOR rebuilt from the reviewed nine-file B229 OS delta.',
             '- ODM, both physical BOOT files, kernel, Galaxy S26+ identity, and 14-day uptime offset retained exactly.',
             '- All OS image inodes, labels, capabilities, raw/compressed hashes, ZIP CRC and whole-file signature checked.',
             '- Existing installer-owned TEE validation JAR retained byte for byte; disposable Bluetooth probes and phone state excluded.',
             '- Fresh F/N, G965N Bluetooth, audio profiles and sustained phonefarm load: NOT_RUN.',
             '- Production qualification: NOT_QUALIFIED.', '', '## Existing G965F runtime evidence', '',
             '```json', json.dumps(qualified, indent=2), '```', '',
             '## Installation tooling', '',
             'Use this directory\'s hash-pinned Deploy-Universal.py and bootstrap/sgdisk-static.',
             'The older B229 installer correctly rejects this different ZIP hash and must not be edited in place.',
             'Direct ZIP installation through the old TWRP UI remains unsupported; use the validated ADB bootstrap.',
             'Preparing or packaging this candidate does not authorize a new fresh wipe or flash.', '']
    (out / 'QUALIFICATION.md').write_text('\n'.join(lines))
    print('BLUETOOTH_V6_1_CANDIDATE_SIGNED_ZIP_READY', json.dumps(receipt), flush=True)
    return 0


if __name__ == '__main__': raise SystemExit(main())
