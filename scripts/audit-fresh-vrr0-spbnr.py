from pathlib import Path
import hashlib
import json
import subprocess
import zipfile

K = Path('/home/mkla1111/s9-port-build/port-kit')
R = K / 'workspace/custom-s947b-u14d-vrr0-20261007'
A = K / 'inspect/fresh-vrr0-spbnr-20261008'
A.mkdir(exist_ok=False)
framework = R / 'tree/system/system/framework/framework.jar'
expected = '203c7fb4f0570d28fec6071a92f518e80a70f5f364737ce2db783f6a85fb4c36'
assert hashlib.sha256(framework.read_bytes()).hexdigest() == expected
with zipfile.ZipFile(framework) as z:
    (A / 'classes6.dex').write_bytes(z.read('classes6.dex'))
jar = K / 'workspace/un1ca/out/tools/bin/apktool.jar'
with zipfile.ZipFile(jar) as z:
    names = set(z.namelist())
    entries = ['com/android/tools/smali/baksmali/Main.class', 'org/jf/baksmali/Main.class']
    entry = next((name for name in entries if name in names), None)
assert entry, 'No standalone baksmali entry point in the existing tool'
main = entry[:-6].replace('/', '.')
command = ['java', '-cp', str(jar), main, 'disassemble', str(A / 'classes6.dex'),
           '-o', str(A / 'smali'), '-c', 'Lcom/samsung/android/lock/SPBnRManager;']
result = subprocess.run(command, capture_output=True, text=True, timeout=120)
(A / 'tool.log').write_text(result.stdout + result.stderr)
assert result.returncode == 0, result.stderr
smali = A / 'smali/com/samsung/android/lock/SPBnRManager.smali'
assert smali.is_file()
reference = K / 'inspect/framework-s10-kg-sdk-candidate/smali_classes6/com/samsung/android/lock/SPBnRManager.smali'
# Decoder formatting can vary; compare the executable smali representation
# excluding annotations such as blacklist and harmless whitespace.
def normalized(path):
    return '\n'.join(line.strip().replace(' blacklist ', ' ') for line in path.read_text().splitlines()
                     if line.strip() and not line.strip().startswith('#'))
report = {
    'framework_sha256': expected,
    'classes6_sha256': hashlib.sha256((A / 'classes6.dex').read_bytes()).hexdigest(),
    'exact_class_sha256': hashlib.sha256(smali.read_bytes()).hexdigest(),
    'reference_sha256': hashlib.sha256(reference.read_bytes()).hexdigest(),
    'normalized_class_matches_reference': normalized(smali) == normalized(reference),
    'scope': 'Read-only disassembly of the final hash-locked build tree framework; no ROM or device changes'
}
(A / 'report.json').write_text(json.dumps(report, indent=2))
print(json.dumps(report, indent=2))
