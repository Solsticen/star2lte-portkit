"""Stage genuine S10 C frontend for existing S9+ HIDL1.0 backend, audit ELF closure."""
import hashlib
import json
from pathlib import Path
import re
import subprocess

kit = Path('/home/mkla1111/s9-port-build/port-kit')
work = kit / 'workspace/un1ca/out/target/star2lte/work_dir'
system = work / 'system/system/lib64'
vendor = work / 'vendor/lib64'
out = kit / 'inspect/sem-hidl-frontend'
payload = out / 'payload'
payload.mkdir(parents=True, exist_ok=True)
frontend = kit / 'inspect/s10-libsec_semHal.so'
baseline = system / 'libsec_semAidl.so'
proxy_name = 'vendor.samsung.hardware.security.sem@1.0.so'
proxy = vendor / proxy_name
sha = lambda path: hashlib.sha256(path.read_bytes()).hexdigest()
def symbols(path):
    text = subprocess.check_output(['readelf', '--dyn-syms', '--wide', str(path)], text=True)
    definitions, imports = set(), []
    for line in text.splitlines():
        match = re.match(r'^\s*\d+:\s+[0-9a-f]+\s+\d+\s+.+?\s+(GLOBAL|WEAK|LOCAL|UNIQUE)\s+(DEFAULT|PROTECTED|HIDDEN|INTERNAL)\s+(\S+)\s+(\S+)', line)
        if match:
            binding, visibility, section, raw_name = match.groups()
            name = raw_name.split('@')[0]
            if section == 'UND' and binding == 'GLOBAL':
                imports.append(name)
            elif section != 'UND' and binding in ['GLOBAL', 'WEAK'] and visibility in ['DEFAULT', 'PROTECTED']:
                definitions.add(name)
    return definitions, imports
def needed(path):
    return re.findall(r'\(NEEDED\).*?\[(.*?)\]', subprocess.check_output(['readelf', '-d', str(path)], text=True))
required = {'sem_hidl_loadTa', 'sem_hidl_invokeCmd', 'sem_hidl_unloadTa'}
assert required <= symbols(frontend)[0]
assert required <= symbols(baseline)[0]
assert proxy_name in needed(frontend)
for path in [frontend, baseline, proxy]:
    data = path.read_bytes()
    assert data[:6] == b'\x7fELF\x02\x01' and int.from_bytes(data[18:20], 'little') == 183
files = {'libsec_semAidl.so': frontend, proxy_name: proxy}
staged = {name: {'source': str(path), 'sha256': sha(path), 'size': path.stat().st_size, 'needed': needed(path)}
          for name, path in files.items()}
closure = {}
missing = []
def collect(name):
    if name in closure:
        return
    path = files.get(name, system / name)
    if not path.is_file() and name not in files:
        path = system / 'bootstrap' / name
    if not path.is_file():
        # Do not use vendor as an implicit fallback for a system-namespace client.
        missing.append(name)
        return
    closure[name] = {'path': str(path), 'needed': needed(path), 'symbols': symbols(path)}
    for dependency in closure[name]['needed']:
        collect(dependency)
for name in files:
    collect(name)
exports = set().union(*(entry['symbols'][0] for entry in closure.values()))
exports.update(symbols(work / 'system/system/bin/bootstrap/linker64')[0])
unresolved = {name: sorted(set(entry['symbols'][1]) - exports) for name, entry in closure.items()}
unresolved = {name: value for name, value in unresolved.items() if value}
assert not missing, missing
assert not unresolved, unresolved
for name, path in files.items():
    (payload / name).write_bytes(path.read_bytes())
assert not (system / proxy_name).exists(), 'Proxy already present: review baseline instead of overwriting'
report = {'frontend_baseline_sha256': sha(baseline), 'staged': staged,
          'required_c_exports': sorted(required), 'missing_system_dependencies': missing,
          'unresolved_strong_imports': unresolved, 'closure_libraries': sorted(closure),
          'abi_evidence': 'Disassembled both C invoke wrappers: uint32 command, byte* input, uint32 input size, byte* output, uint32 output capacity; both forward to corresponding SehSem::invokeCmd with same argument types.',
          'scope': 'Original S10 ELF frontend bytes unmodified, installed at AIDL filename to satisfy existing Tlc DT_NEEDED. Original S9+ vendor HIDL proxy copied to system namespace. No AIDL backend advertised, command/status/TA/access-control code unmodified.',
          'status': 'STAGED_ELF_CLOSURE_PASS_RUNTIME_PENDING'}
(out / 'manifest.json').write_text(json.dumps(report, indent=2))
print(json.dumps(report, indent=2))
