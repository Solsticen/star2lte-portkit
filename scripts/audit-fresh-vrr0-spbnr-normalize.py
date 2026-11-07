from pathlib import Path
import hashlib
import json
import subprocess

K = Path('/home/mkla1111/s9-port-build/port-kit')
A = K / 'inspect/fresh-vrr0-spbnr-20261008'
dest = A / 'smali-locals'
assert not dest.exists()
jar = K / 'workspace/un1ca/out/tools/bin/apktool.jar'
result = subprocess.run(['java', '-cp', str(jar), 'com.android.tools.smali.baksmali.Main',
                         'disassemble', str(A / 'classes6.dex'), '-o', str(dest),
                         '-c', 'Lcom/samsung/android/lock/SPBnRManager;',
                         '--use-locals', '--sequential-labels'], capture_output=True, text=True, timeout=120)
assert result.returncode == 0, result.stderr
current = dest / 'com/samsung/android/lock/SPBnRManager.smali'
reference = K / 'inspect/framework-s10-kg-sdk-candidate/smali_classes6/com/samsung/android/lock/SPBnRManager.smali'
report = json.loads((A / 'report.json').read_text())
report['locals_sequential_class_sha256'] = hashlib.sha256(current.read_bytes()).hexdigest()
report['locals_sequential_class_matches_reference'] = current.read_bytes() == reference.read_bytes()
report['initial_comparison_note'] = 'Initial disassembly used .registers/address labels; reference uses .locals/sequential labels.'
(A / 'normalized-report.json').write_text(json.dumps(report, indent=2))
print(json.dumps(report, indent=2))
