"""Bounded, serial-pinned runtime snapshots; retain partial output on timeouts."""

from pathlib import Path as _DeviceMarkerPath
_device_markers = _DeviceMarkerPath(__file__).resolve().parents[1].joinpath('private/device-markers.txt').read_text(encoding='ascii').splitlines()
if len(_device_markers) != 3 or any(len(v.strip()) < 8 for v in _device_markers):
    raise RuntimeError('Restore private/device-markers.txt with the three original device markers')
DEVICE_SERIAL_F, DEVICE_SERIAL_N = (v.strip() for v in _device_markers[:2])
import json
from pathlib import Path
import subprocess

root = Path('outputs/debug-20261006/metadata-sem')
adb = [r'C:\adb\adb.exe', '-s', DEVICE_SERIAL_F]
queries = {
    'sem-postboot-state.txt': ['shell', 'date; cat /proc/uptime; getprop sys.boot_completed; getprop init.svc.sem_hal; getprop ro.security.knoxmatrix; getenforce; ps -A | grep -i sem; sha256sum /system/lib64/libsec_semAidl.so /system/lib64/vendor.samsung.hardware.security.sem@1.0.so'],
    'sem-postboot-tag-log.txt': ['shell', "logcat -b main -b system -d -v threadtime -t 500 'SEC_ESE_HIDL_CLIENT:V' 'SEC_ESE_Service:V' 'SEC_ESE_LIB:V' 'ServiceManagerCppClient:V' 'hwservicemanager:V' '*:S' > /data/local/tmp/portkit-sem-hidl/runtime-tag-log.txt; tail -c 16000 /data/local/tmp/portkit-sem-hidl/runtime-tag-log.txt"],
    'sem-postboot-crash.txt': ['logcat', '-b', 'crash', '-d', '-v', 'threadtime'],
}
summary = {}
for name, args in queries.items():
    try:
        result = subprocess.run(adb + args, capture_output=True, timeout=12)
        data = result.stdout + result.stderr
        summary[name] = {'exit_code': result.returncode, 'bytes': len(data)}
    except subprocess.TimeoutExpired as failure:
        data = (failure.stdout or b'') + (failure.stderr or b'')
        summary[name] = {'timeout': True, 'bytes': len(data)}
    (root / name).write_bytes(data)
    print(json.dumps({name: summary[name]}), flush=True)
    if name.endswith('state.txt'):
        print(data.decode(errors='replace'), flush=True)
    if summary[name].get('timeout'):
        break
(root / 'sem-runtime-read-summary.json').write_text(json.dumps(summary, indent=2))
