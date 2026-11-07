from pathlib import Path
import zipfile
W=Path('/home/mkla1111/s9-port-build/port-kit/workspace/un1ca/out/target/star2lte/work_dir/system')
for p in W.rglob('*'):
 if p.suffix not in ['.jar','.apk']:continue
 try:
  with zipfile.ZipFile(p) as z:
   for n in z.namelist():
    if n.endswith('.dex') and b'SecImsServiceConnector' in z.read(n):print(str(p),n,flush=True);break
 except (OSError,zipfile.BadZipFile):pass
