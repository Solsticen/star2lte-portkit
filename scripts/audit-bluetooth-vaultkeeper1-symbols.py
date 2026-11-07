"""Audit actual-device --list closures without executing Android entrypoints."""
from pathlib import Path
import hashlib
import json
import re
import subprocess
import tarfile

kit = Path('/home/mkla1111/s9-port-build/port-kit')
bundle = kit / 'inspect/bluetooth-vk1-symbols.tar.gz'
root = kit / 'inspect/bluetooth-vk1-symbols'
root.mkdir(exist_ok=True)
with tarfile.open(bundle) as archive:
    archive.extractall(root, filter='data')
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
    for path, (_, requests) in parsed.items():
        unresolved = sorted(f'{n}@{v}' if v else n for n, v in requests - provided)
        if unresolved:
            missing[path.name] = unresolved
    results[entry] = {
        'closure_file_count': len(files), 'unresolved_strong_symbols': missing,
        'files': {p.name: hashlib.sha256(p.read_bytes()).hexdigest() for p in files},
        'loader_paths': paths,
    }
failed = any(r['unresolved_strong_symbols'] for r in results.values())
result = {'status': 'FAIL' if failed else 'PASS_STATIC_CLOSURE_NOT_RUNTIME',
          'symbol_versions_checked': True, 'entrypoints_executed': False,
          'archive_sha256': hashlib.sha256(bundle.read_bytes()).hexdigest(),
          'closures': results,
          'limitations': ['Does not run constructors, JNI_OnLoad, HAL or TA',
                         'Symbol availability alone does not establish ABI semantics',
                         'Does not verify every provider chosen among duplicate SONAMEs']}
out = kit / 'inspect/bluetooth-vk1-symbol-audit.json'
out.write_text(json.dumps(result, indent=2) + '\n')
print('VAULTKEEPER1_STATIC_CLOSURE', result['status'])
for name, info in results.items():
    print(name, 'FILES', info['closure_file_count'],
          'UNRESOLVED', json.dumps(info['unresolved_strong_symbols']))
if failed:
    raise SystemExit(1)
