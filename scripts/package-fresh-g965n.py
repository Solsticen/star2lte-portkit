"""Package and sign measured G965N images. Does not claim first-boot acceptance."""
import hashlib
import importlib.util
import json
import subprocess
import zipfile
from pathlib import Path

K = Path('/home/mkla1111/s9-port-build/port-kit')
U = K / 'workspace/un1ca'
R = K / 'workspace/fresh-g965n'
P = R / 'payload'
O = R / 'out'
O.mkdir(exist_ok=True)

def digest(path):
    h = hashlib.sha256()
    with path.open('rb') as f:
        while block := f.read(8 * 1024 * 1024): h.update(block)
    return h.hexdigest()

manifest = json.loads((R / 'build-manifest.json').read_text())
# Fresh setup has no SIM backend. Require the tested NFC unsupported profile
# before producing this release; the ungated Samsung extension crashes at boot.
nfc_profile = manifest.get('nfc_unsupported', {})
assert nfc_profile.get('user_authorized') is True
assert nfc_profile.get('framework_retained') is True
assert nfc_profile.get('backend_declared') is False
updater = K / 'assets/installer/updater-star2lte-compatible'
assert digest(updater) == '5a2706c9825558f91f45b4db5dc0cd9a82971128cadfad7cceed6153eb5d1d45'
assert manifest['model'] == 'SM-G965N' and manifest['kernel_config_sha256'] == 'a61100b3aeb96fd87247052285bf2ac2ba590b81fc7d63527b03c7f41d980354'
for name, entry in manifest['payloads'].items():
    if name == 'boot':
        assert digest(P / 'boot.img') == entry['sha256']
    else:
        assert digest(P / (name + '.new.dat.br')) == entry['compressed_sha256']
        blocks = entry['size'] // 4096
        assert (P / (name + '.transfer.list')).read_text() == f'4\n{blocks}\n0\n0\nnew 2,0,{blocks}\n'
        assert (P / (name + '.patch.dat')).stat().st_size == 0

script = '''ui_print("PortKit Android 16 / One UI 8 - G965N v4 FRESH");
ui_print("FRESH INSTALL: USERDATA will be erased. Prepared 9500/1300/700 MiB layout required.");
assert(getprop("ro.boot.em.model") == "SM-G965N");
assert(getprop("ro.bootloader") == "G965NKSU5FVG2");
assert(getprop("ro.boot.revision") == "26");
package_extract_file("portkit/preflight.sh", "/tmp/portkit-fresh-preflight.sh");
package_extract_file("portkit/format.sh", "/tmp/portkit-fresh-format.sh");
assert(run_program("/sbin/sh", "/tmp/portkit-fresh-preflight.sh") == 0);
ui_print("Layout verified. Formatting fresh userdata (or validating empty prepared staging) and auxiliary filesystems.");
assert(run_program("/sbin/sh", "/tmp/portkit-fresh-format.sh") == 0);
'''
for name, fraction in [('system', 0.75), ('vendor', 0.15), ('odm', 0.08)]:
    script += f'''ui_print("Writing {name.upper()}...");
show_progress({fraction}, 0);
assert(block_image_update("/dev/block/platform/11120000.ufs/by-name/{name.upper()}", package_extract_file("{name}.transfer.list"), "{name}.new.dat.br", "{name}.patch.dat"));
'''
script += '''ui_print("Writing source-built G965N KOR boot image...");
assert(package_extract_file("boot.img", "/dev/block/platform/11120000.ufs/by-name/BOOT"));
assert(run_program("/sbin/sync") == 0);
set_progress(1.0);
ui_print("Install complete. Reboot system. First boot may optimize applications.");
'''
unsigned = O / 'PortKit_OneUI8_Android16_G965N_v4-fresh-unsigned.zip'
signed = O / 'PortKit_OneUI8_Android16_G965N_v4-fresh-sign.zip'
with zipfile.ZipFile(unsigned, 'w', compression=zipfile.ZIP_STORED, allowZip64=True) as z:
    z.write(updater, 'META-INF/com/google/android/update-binary')
    z.writestr('META-INF/com/google/android/updater-script', script)
    z.write(K / 'scripts/fresh-g965n-preflight.sh', 'portkit/preflight.sh')
    z.write(K / 'scripts/fresh-g965n-format.sh', 'portkit/format.sh')
    z.write(K / 'scripts/fresh-g965n-stage.sh', 'portkit/stage.sh')
    z.write(R / 'build-manifest.json', 'portkit/build-manifest.json')
    for path in sorted(P.iterdir()): z.write(path, path.name)
subprocess.run([str(U / 'out/tools/bin/signapk'), '-w', str(K / 'private/ota/portkit_ota.x509.pem'),
                str(K / 'private/ota/portkit_ota.pk8'), str(unsigned), str(signed)], check=True)
spec = importlib.util.spec_from_file_location('portkit', K / 'tools/portkit.py')
module = importlib.util.module_from_spec(spec)
spec.loader.exec_module(module)
with zipfile.ZipFile(signed) as z:
    assert len(z.namelist()) == len(set(z.namelist()))
    assert z.testzip() is None
    module.verify_zip_signature(signed, z.namelist(), z)
    assert z.read('META-INF/com/google/android/updater-script').decode() == script
    assert hashlib.sha256(z.read('META-INF/com/google/android/update-binary')).hexdigest() == digest(updater)
    assert all(not any(word in n.lower() for word in ('aroma', 'kernel.zip', 'kernelsu', 'trickystore')) for n in z.namelist())
    assert z.read('boot.img') == (P / 'boot.img').read_bytes()
    for name in ('system', 'vendor', 'odm'):
        h = hashlib.sha256()
        with z.open(name + '.new.dat.br') as f:
            while block := f.read(8 * 1024 * 1024): h.update(block)
        assert h.hexdigest() == manifest['payloads'][name]['compressed_sha256']
result = {'zip': str(signed), 'size': signed.stat().st_size, 'sha256': digest(signed),
          'whole_file_signature': 'PASS', 'zip_crc': 'PASS', 'payload_hashes': 'PASS',
          'fresh_first_boot': 'PENDING', 'reboot_persistence': 'PENDING',
          'layout': '9500 MiB SYSTEM / 1300 MiB VENDOR / 700 MiB ODM; 4096-byte disk sectors',
          'updater_sha256': digest(updater), 'old_twrp_install': 'ADB bootstrap required for ZIP64 reader limitation',
          'clean_source_rebuild': False}
(O / 'release-verification.json').write_text(json.dumps(result, indent=2))
(O / (signed.name + '.sha256')).write_text(result['sha256'] + '  ' + signed.name + '\n')
print('SIGNED_FRESH_ZIP_VERIFIED', json.dumps(result), flush=True)
