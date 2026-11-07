from pathlib import Path
import json,subprocess
K=Path('/home/mkla1111/s9-port-build/port-kit');R=K/'inspect/phonefarm-consistency';W=K/'workspace/un1ca/out/target/star2lte/work_dir';J=(K/'workspace/apksig-helper/apksig-classpath.txt').read_text().strip()
a=json.loads((R/'build-remove-apks.json').read_text())
subprocess.run(['java','-cp',J+':'+str(K/'workspace/apksig-helper'),'ApkSignerDigest']+[str(W/c['build_path']) for c in a],check=True)
