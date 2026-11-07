from pathlib import Path
import hashlib
import io
import subprocess
import zipfile

kit = Path('/home/mkla1111/s9-port-build/port-kit')
source = kit / 'workspace/un1ca/out/target/star2lte/work_dir/system/system/apex/com.google.android.permission_compressed.apex'
out = kit / 'inspect/permission-apex-baseline'
out.mkdir(exist_ok=True)
raw = source.read_bytes()
print('CAPEX_SHA256', hashlib.sha256(raw).hexdigest())
with zipfile.ZipFile(io.BytesIO(raw)) as capex:
    inner = capex.read('original_apex')
with zipfile.ZipFile(io.BytesIO(inner)) as apex:
    payload = apex.read('apex_payload.img')
image = out / 'apex_payload.img'
image.write_bytes(payload)
jar = out / 'service-permission.jar'
subprocess.run(['debugfs', '-R', f'dump /javalib/service-permission.jar {jar}', str(image)], check=True)
print('SERVICE_PERMISSION_SHA256', hashlib.sha256(jar.read_bytes()).hexdigest())
