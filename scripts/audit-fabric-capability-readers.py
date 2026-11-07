"""Read-only string-reference inventory, not a proof of semantic reachability."""
import json
from pathlib import Path
import zipfile
root = Path('/home/mkla1111/s9-port-build/port-kit/workspace/un1ca/out/target/star2lte/work_dir')
needles = [b'ro.security.knoxmatrix', b'SEC_PRODUCT_FEATURE_SECURITY_SUPPORT_KNOX_MATRIX',
           b'knox.knoxmatrix.status', b'com.samsung.security.fabric.cryptod.IFabricCryptoService/default']
findings = []
scanned = 0
errors = []
for suffix in ('*.apk', '*.jar'):
    for path in root.rglob(suffix):
        try:
            with zipfile.ZipFile(path) as archive:
                for entry in archive.namelist():
                    if entry.endswith('.dex'):
                        scanned += 1
                        data = archive.read(entry)
                        matches = [n.decode() for n in needles if n in data]
                        if matches:
                            findings.append({'file': str(path.relative_to(root)), 'entry': entry, 'needles': matches})
        except Exception as exc:
            errors.append({'file': str(path.relative_to(root)), 'error': type(exc).__name__})
report = {'scanned_dex_entries': scanned, 'findings': findings, 'errors': errors,
          'scope': 'Saved build tree; references only; installed capability/runtime probes reported separately'}
Path('/home/mkla1111/s9-port-build/port-kit/inspect/rkp-fabric-fix/fabric-capability-readers.json').write_text(json.dumps(report, indent=2))
print(json.dumps(report, indent=2))
