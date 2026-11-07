"""Offline comparison only; never patches framework or KG enforcement."""
from pathlib import Path
import hashlib
import json
import re
import subprocess

kit = Path('/home/mkla1111/s9-port-build/port-kit')
inspect = kit / 'inspect'
source = inspect / 'services.jar'
assert hashlib.sha256(source.read_bytes()).hexdigest() == (
    'be58f8cea801a2a03ec608172f46b46ba0288edd7139ac796f8933a8caac190d')
decoded = inspect / 'duhan-reference-services'
if not (decoded / 'apktool.yml').is_file():
    subprocess.run([
        str(kit / 'workspace/un1ca/out/tools/bin/apktool'),
        'd', '-r', '-j', '4', str(source), '-o', str(decoded),
    ], check=True)

def only(root, name):
    found = list(root.rglob(name))
    assert len(found) == 1, (name, len(found))
    return found[0]

def natives(root):
    return sorted(line.split(' native ', 1)[1]
                  for line in only(root, 'VaultKeeperService.smali').read_text().splitlines()
                  if line.startswith('.method ') and ' native ' in line)

stock = inspect / 'g965-services-original'
donor = inspect / 's731-services-original'
lines = only(decoded, 'SystemServer.smali').read_text().splitlines()
start = next(i for i, line in enumerate(lines) if '"StartKnoxGuard"' in line)
prior = next((line.strip() for line in reversed(lines[:start]) if line.strip()), '')
assert prior.startswith('goto '), prior
destination = prior.split()[-1]
stop = next(i for i in range(start + 1, len(lines)) if lines[i].strip() == destination)

elfs = {}
for name in ['libvkjni.so', 'libvkmanager.so']:
    file = inspect / name
    dynamic = subprocess.run(['readelf', '-d', str(file)], check=True,
                             capture_output=True, text=True).stdout
    elfs[name] = {
        'sha256': hashlib.sha256(file.read_bytes()).hexdigest(),
        'needed': re.findall(r'\(NEEDED\).*\[(.+?)\]', dynamic),
    }

kg = inspect / 's731-kg-client/smali/com/samsung/android/kgclient'
def method(file, signature):
    text = file.read_text()
    blocks = re.findall(r'^\.method [\s\S]*?^\.end method', text, re.M)
    matches = [b for b in blocks if b.splitlines()[0].endswith(' ' + signature)]
    assert len(matches) == 1, (file, signature, len(matches))
    return matches[0]

first_api = method(kg / 'utils/e.smali', 'm()I')
assert 'ro.product.first_api_level' in first_api
lock = method(kg / 'processors/f.smali', 'a()V')
assert '"3010"' in lock
receiver_lines = {}
for name in ['SystemIntentReceiver', 'SelfupdateReceiver']:
    file = kg / 'receiver' / (name + '.smali') if name == 'SystemIntentReceiver' else (
        kg / 'selfupdate' / (name + '.smali'))
    content = file.read_text().splitlines()
    pos = next(i for i, line in enumerate(content) if '/utils/e;->m()I' in line)
    receiver_lines[name] = {'file': str(file), 'start_line': pos + 1,
                            'excerpt': content[pos:pos + 24]}

result = {
    'status': 'READ_ONLY_COMPARISON_NO_DEVICE_OR_FRAMEWORK_PATCH',
    'reference_services_sha256': hashlib.sha256(source.read_bytes()).hexdigest(),
    'vaultkeeper_native_count': len(natives(decoded)),
    'native_signatures_match_stock': natives(decoded) == natives(stock),
    'native_signatures_match_donor': natives(decoded) == natives(donor),
    'duhan_systemserver': {
        'preceding_unconditional_jump': prior,
        'knoxguard_start_line': start + 1,
        'jump_destination_line': stop + 1,
        'kg_block_is_skipped': stop > start,
        'start_excerpt': lines[start - 3:start + 13],
        'destination_excerpt': lines[stop:stop + 5],
    },
    'reference_native_libraries': elfs,
    'donor_launch_api_method': first_api,
    'donor_receiver_checks': receiver_lines,
    'donor_lock_code_3010_present': True,
    'conclusions': [
        'Duhan retains newer SE KG classes but unconditionally skips registering its KG service.',
        'Duhan runtime lacks KG client; it is not a working legacy KG implementation to copy.',
        'All three VaultKeeperService native declaration sets match; runtime compatibility is unproven.',
        'Duhan JNI manager depends on newer AIDL VaultKeeper, not stock S9 HIDL1.0.',
        'Donor KG client separately rejects positive launch API values below30.',
    ],
}
path = inspect / 'duhan-framework-comparison.json'
path.write_text(json.dumps(result, indent=2) + '\n')
print('READ_ONLY_FRAMEWORK_AUDIT_COMPLETE', path)
print('DUHAN_KG_START_SKIPPED', result['duhan_systemserver']['kg_block_is_skipped'])
print('VAULTKEEPER_NATIVE_DECLARATIONS', result['vaultkeeper_native_count'])
