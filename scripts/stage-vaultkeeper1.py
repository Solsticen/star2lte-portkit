"""Stage genuine S9 VaultKeeper 1.0; no secure-state or KG-check patches."""
from pathlib import Path
import hashlib
import json
import shutil
import struct
import subprocess
import tarfile

kit = Path('/home/mkla1111/s9-port-build/port-kit')
stock = kit / 'workspace/un1ca/out/fw/SM-G965F_PHN'
audit = json.loads((kit / 'inspect/vaultkeeper-stock-audit.json').read_text())
stage = kit / 'inspect/vaultkeeper1-candidate'
stage.mkdir(exist_ok=True)
records = {}

def sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()

def executable_sections(path):
    raw = path.read_bytes()
    assert raw[:6] == b'\x7fELF\x02\x01'
    off = struct.unpack_from('<Q', raw, 40)[0]
    stride, count, names_index = struct.unpack_from('<HHH', raw, 58)
    def section(i):
        return struct.unpack_from('<IIQQQQIIQQ', raw, off + i * stride)
    table = section(names_index)
    names = raw[table[4]:table[4] + table[5]]
    code = {}
    for i in range(count):
        s = section(i)
        if s[2] & 4:
            name = names[s[0]:].split(b'\0', 1)[0].decode()
            code[name] = hashlib.sha256(raw[s[4]:s[4] + s[5]]).hexdigest()
    assert '.text' in code
    return code

mapping = {
    'system/system/lib64/libvkjni.so': 'system/lib64/libvkjni.so',
    'system/system/lib64/libvkmanager.so': 'system/lib64/hw/vaultkeeper1/libvkmanager_s9.so',
    'system/system/lib64/vendor.samsung.hardware.security.vaultkeeper@1.0.so':
        'system/lib64/hw/vaultkeeper1/vendor.samsung.hardware.security.vaultkeeper@1.0.so',
    'vendor/bin/vaultkeeperd': 'vendor/bin/vaultkeeperd',
    'vendor/bin/vendor.samsung.hardware.security.vaultkeeper@1.0-service':
        'vendor/bin/vendor.samsung.hardware.security.vaultkeeper@1.0-service',
    'vendor/lib64/libvkmanager_vendor.so': 'vendor/lib64/vaultkeeper1/libvkmanager_vendor.so',
    'vendor/lib64/libvkservice.so': 'vendor/lib64/vaultkeeper1/libvkservice.so',
    'vendor/lib64/vendor.samsung.hardware.security.vaultkeeper@1.0.so':
        'vendor/lib64/vaultkeeper1/vendor.samsung.hardware.security.vaultkeeper@1.0.so',
    'vendor/lib64/libdsms_vendor.so': 'vendor/lib64/vaultkeeper1/libdsms_vendor.so',
    'vendor/lib64/libMcClient.so': 'vendor/lib64/vaultkeeper1/libMcClient.so',
}
for source_rel, target_rel in mapping.items():
    src = stock / source_rel
    if source_rel in audit['files']:
        assert sha(src) == audit['files'][source_rel]['sha256'], source_rel
    raw = src.read_bytes()
    assert raw[:6] == b'\x7fELF\x02\x01'
    assert int.from_bytes(raw[18:20], 'little') == 183
    dst = stage / target_rel
    dst.parent.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(src, dst)
    old_needed = subprocess.check_output(['patchelf', '--print-needed', str(src)], text=True).splitlines()
    if target_rel == 'system/lib64/libvkjni.so':
        subprocess.run(['patchelf', '--replace-needed', 'libvkmanager.so',
                        'libvkmanager_s9.so', str(dst)], check=True)
    if dst.name == 'libvkmanager_s9.so':
        subprocess.run(['patchelf', '--set-soname', 'libvkmanager_s9.so', str(dst)], check=True)
    # Existing isolated system namespace permits hw subdirectories.
    runpath = '/system/lib64/hw/vaultkeeper1' if target_rel.startswith('system/') else '/vendor/lib64/vaultkeeper1'
    subprocess.run(['patchelf', '--set-rpath', runpath, str(dst)], check=True)
    new_needed = subprocess.check_output(['patchelf', '--print-needed', str(dst)], text=True).splitlines()
    expected = ['libvkmanager_s9.so' if n == 'libvkmanager.so' and
                target_rel == 'system/lib64/libvkjni.so' else n for n in old_needed]
    assert new_needed == expected
    assert executable_sections(src) == executable_sections(dst), target_rel
    context = ('u:object_r:vaultkeeperd_exec:s0' if '/bin/' in target_rel else
               'u:object_r:system_lib_file:s0' if target_rel.startswith('system/') else
               'u:object_r:vendor_file:s0')
    records[target_rel] = {'source': source_rel, 'source_sha256': sha(src),
                          'sha256': sha(dst), 'size': dst.stat().st_size,
                          'needed': new_needed, 'runpath': runpath,
                          'code_sections_unchanged': True, 'context': context,
                          'mode': '0755' if '/bin/' in target_rel else '0644'}

for src_rel, dst_rel in {
    'vendor/etc/init/vaultkeeper_common.rc': 'vendor/etc/init/vaultkeeper_common.rc',
    'vendor/etc/vintf/manifest/vaultkeeper_manifest.xml': 'vendor/etc/vintf/manifest/vaultkeeper_manifest.xml',
}.items():
    src = stock / src_rel
    assert sha(src) == audit['files'][src_rel]['sha256']
    dst = stage / dst_rel
    dst.parent.mkdir(parents=True, exist_ok=True)
    text = src.read_text()
    if dst.suffix == '.rc':
        text = text.replace('    disabled\n', '    disabled\n    stdio_to_kmsg\n')
        assert text.count('stdio_to_kmsg') == 2
    dst.write_text(text)
    records[dst_rel] = {'source': src_rel, 'source_sha256': sha(src),
                       'sha256': sha(dst), 'size': dst.stat().st_size,
                       'context': 'u:object_r:vendor_configs_file:s0', 'mode': '0644'}

result = {'status': 'CANDIDATE_NOT_INSTALLED_NOT_RUNTIME_VERIFIED', 'files': records,
          'preserved': ['KG client and framework checks', 'secure state and enrollment',
                        'existing AIDL libvkmanager.so', 'global shared libraries',
                        'first_api_level26', 'EFS and existing user keys'],
          'remaining': ['Actual-device linker dependency and symbol checks',
                        'Enforcing runtime HAL/Trustonic verification',
                        'Legacy KG framework/client API compatibility']}
(stage / 'manifest.json').write_text(json.dumps(result, indent=2) + '\n')
with tarfile.open(kit / 'inspect/vaultkeeper1-candidate.tar', 'w') as archive:
    for rel in records:
        archive.add(stage / rel, arcname=rel)
    archive.add(stage / 'manifest.json', arcname='manifest.json')
print('VAULTKEEPER1_CANDIDATE_FILES', len(records))
print('ALL_ELF_EXECUTABLE_SECTIONS_UNCHANGED')
print('OUTPUT', stage)
