"""Bounded read-only soak on the explicitly pinned S9+; retain complete logs."""

from pathlib import Path as _DeviceMarkerPath
_device_markers = _DeviceMarkerPath(__file__).resolve().parents[1].joinpath('private/device-markers.txt').read_text(encoding='ascii').splitlines()
if len(_device_markers) != 3 or any(len(v.strip()) < 8 for v in _device_markers):
    raise RuntimeError('Restore private/device-markers.txt with the three original device markers')
DEVICE_SERIAL_F, DEVICE_SERIAL_N = (v.strip() for v in _device_markers[:2])
import json
from pathlib import Path
import subprocess
import time
from datetime import datetime, timezone

ADB = r'C:\adb\adb.exe'
SERIAL = DEVICE_SERIAL_F
OUT = Path('outputs/debug-20261005/rkp-fabric-fix/fabric-soak')
OUT.mkdir(parents=True, exist_ok=True)
DURATION = 1800
STATE = ('date; cat /proc/sys/kernel/random/boot_id; cat /proc/uptime; '
         'getprop sys.boot_completed; getprop init.svc.fabric_crypto; '
         'ps -A | grep -i fabric; service list | grep -i fabric; '
         'echo PORTKIT_SAMPLE_END')
start = time.monotonic()
record = {'serial': SERIAL, 'start_utc': datetime.now(timezone.utc).isoformat(),
          'planned_seconds': DURATION, 'samples': [], 'status': 'RUNNING'}
with (OUT / 'live-all-log.txt').open('wb') as log, (OUT / 'live-log-stderr.txt').open('wb') as errors:
    proc = subprocess.Popen([ADB, '-s', SERIAL, 'logcat', '-b', 'all', '-v', 'threadtime', '-T', '1'], stdout=log, stderr=errors)
    try:
        while True:
            elapsed = time.monotonic() - start
            sample = {'elapsed_seconds': round(elapsed, 2)}
            try:
                result = subprocess.run([ADB, '-s', SERIAL, 'shell', STATE], capture_output=True, text=True, timeout=15)
                sample.update(returncode=result.returncode, state=result.stdout, stderr=result.stderr)
            except subprocess.TimeoutExpired:
                sample['error'] = 'ADB_SAMPLE_TIMEOUT'
            record['samples'].append(sample)
            record['logcat_exit_code'] = proc.poll()
            (OUT / 'soak-progress.json').write_text(json.dumps(record, indent=2), encoding='utf-8')
            print(json.dumps({'elapsed_seconds': round(elapsed), 'sample_ok': sample.get('returncode') == 0,
                              'logcat_running': proc.poll() is None}), flush=True)
            if proc.poll() is not None:
                record['status'] = 'INCOMPLETE_LOGCAT_EXITED'
                break
            if (OUT / 'live-all-log.txt').stat().st_size > 800_000_000:
                record['status'] = 'INCOMPLETE_LOG_SIZE_LIMIT'
                break
            if elapsed >= DURATION:
                record['status'] = 'CAPTURE_COMPLETE_REVIEW_REQUIRED'
                break
            time.sleep(min(60, DURATION - elapsed))
    finally:
        proc.terminate()
        try:
            proc.wait(timeout=5)
        except subprocess.TimeoutExpired:
            proc.kill()
            proc.wait()
        record['actual_seconds'] = round(time.monotonic() - start, 2)
        record['end_utc'] = datetime.now(timezone.utc).isoformat()
        (OUT / 'soak-progress.json').write_text(json.dumps(record, indent=2), encoding='utf-8')
