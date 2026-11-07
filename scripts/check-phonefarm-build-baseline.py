from pathlib import Path
import json,hashlib
K=Path('/home/mkla1111/s9-port-build/port-kit'); W=K/'workspace/un1ca/out/target/star2lte/work_dir'
m=json.loads((K/'inspect/phonefarm-consistency/manifest-buildcheck.json').read_text())
for c in m['changes']:
 p=c['path']; rel='system'+p if p.startswith('/system/') else 'system'+p if p.startswith('/product/') else p.lstrip('/')
 f=W/rel; actual=hashlib.sha256(f.read_bytes()).hexdigest() if f.is_file() else None
 if actual not in [c['before'],c['after']]: print(json.dumps(dict(path=p,expected=c['before'],actual=actual)))
print('BUILD_BASELINE_CHECK_COMPLETE')
