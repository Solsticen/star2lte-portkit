"""Audit actual-device Bluetooth closure rehydrated by exact target file hashes."""
from pathlib import Path
import hashlib
import json
import re
import subprocess
kit = Path('/home/mkla1111/s9-port-build/port-kit')
root = kit / 'inspect/bluetooth-vk1-hash-rehydrated'
rehydration = json.loads((kit / 'inspect/bluetooth-vk1-rehydration.json').read_text())
assert rehydration['status'] == 'ALL_TARGET_HASHES_MATCH'
# Bionic IFUNC types print as '<OS specific>: 10'; do not use positional columns.
pattern = re.compile(r'^\s*\d+:\s+\S+\s+\S+\s+.+?\s+(GLOBAL|WEAK|LOCAL|UNIQUE)\s+(DEFAULT|PROTECTED|HIDDEN|INTERNAL)\s+(\S+)\s+(\S+)')
def symbols(path):
    defs, undef = set(), set()
    output = subprocess.check_output(['readelf', '--dyn-syms', '--wide', str(path)], text=True)
    for line in output.splitlines():
        m = pattern.match(line)
        if not m:
            continue
        bind, visibility, ndx, symbol = m.groups()
        split = symbol.split('@', 1)
        name = split[0]
        version = split[1].lstrip('@') if len(split) == 2 else None
        if ndx == 'UND' and bind == 'GLOBAL':
            undef.add((name, version))
        elif ndx != 'UND' and bind in ['GLOBAL', 'WEAK'] and visibility in ['DEFAULT', 'PROTECTED']:
            defs.add((name, version))
            if '@@' in symbol or version is None:
                defs.add((name, None))
    return defs, undef

# Android16 Bionic resolves a missing requested DSO version against a genuine
# VER_NDX_GLOBAL definition. Preserve strict matches and record this fallback.
def global_definitions_and_versions(path):
    dynamic = subprocess.check_output(['readelf', '--dyn-syms', '--wide', str(path)], text=True)
    globals_ = set()
    for line in dynamic.splitlines():
        m = pattern.match(line)
        if m:
            bind, vis, ndx, sym = m.groups()
            if ndx != 'UND' and bind in ['GLOBAL', 'WEAK'] and vis in ['DEFAULT', 'PROTECTED'] and '@' not in sym:
                globals_.add(sym)
    version_text = subprocess.check_output(['readelf', '-V', str(path)], text=True)
    definitions = set()
    if 'Version definition section' in version_text:
        section = version_text.split('Version definition section', 1)[1].split('Version needs section', 1)[0]
        definitions = set(re.findall(r'Name: (\S+)', section))
    return globals_, definitions

results = {}
linker = root / '_system_bin_bootstrap_linker64'
assert linker.is_file()
for listing in sorted(root.glob('*.list')):
    entry = listing.name.removesuffix('.list')
    paths = re.findall(r'=> (/(?:vendor|system|apex)/\S+)', listing.read_text())
    files = [root / entry, linker] + [root / p.replace('/', '_') for p in paths]
    files = list(dict.fromkeys(files))
    parsed = {p: symbols(p) for p in files}
    provided = set().union(*(p[0] for p in parsed.values()))
    missing = {}
    version_metadata = {p: global_definitions_and_versions(p) for p in files}
    global_version_fallbacks = []
    for path, (_, requests) in parsed.items():
        unresolved = []
        for n, v in sorted(requests - provided, key=lambda item: (item[0], item[1] or '')):
            compatible = [str(p.name) for p, (globals_, versions) in version_metadata.items() if v is not None and n in globals_ and v not in versions]
            if compatible:
                global_version_fallbacks.append({'consumer': path.name, 'symbol': n, 'requested_version': v, 'genuine_global_providers': compatible})
            else:
                unresolved.append(f'{n}@{v}' if v else n)
        if unresolved:
            missing[path.name] = unresolved
    results[entry] = {
        'closure_file_count': len(files), 'unresolved_strong_symbols': missing, 'bionic_global_version_fallbacks': global_version_fallbacks,
        'files': {p.name: hashlib.sha256(p.read_bytes()).hexdigest() for p in files},
        'loader_paths': paths,
    }
failed = any(r['unresolved_strong_symbols'] for r in results.values())
result = {'status': 'FAIL' if failed else 'PASS_STATIC_CLOSURE_NOT_RUNTIME',
          'symbol_versions_checked': True, 'entrypoints_executed': False,
          'actual_device_hash_manifest_sha256': hashlib.sha256((kit / 'inspect/bluetooth-target-closure-hashes.txt').read_bytes()).hexdigest(),
          'closures': results,
          'limitations': ['Does not run constructors, JNI_OnLoad, HAL or TA',
                         'Symbol availability alone does not establish ABI semantics',
                         'Does not verify every provider chosen among duplicate SONAMEs']}
out = kit / 'inspect/bluetooth-vk1-hash-symbol-audit.json'
out.write_text(json.dumps(result, indent=2) + '\n')
print('VAULTKEEPER1_STATIC_CLOSURE', result['status'])
for name, info in results.items():
    print(name, 'FILES', info['closure_file_count'],
          'UNRESOLVED', json.dumps(info['unresolved_strong_symbols']))
if failed:
    raise SystemExit(1)
