"""Review F/N qualification evidence; no device mutation or warning suppression."""
from pathlib import Path
import collections
import json
import re
import sys

out = Path(sys.argv[1])
text = (out / 'samples.txt').read_text(errors='replace')
if not (out / 'done').is_file():
    raise SystemExit('Collector incomplete: no done marker')
start = int(re.search(r'^start_epoch=(\d+)', text, re.M)[1])
end = int(re.search(r'^end_epoch=(\d+)', text, re.M)[1])
names = ['system_server', 'surfaceflinger', 'audioserver', 'cameraserver',
         'media.codec', 'netd', 'vold', 'keystore2', 'media.metrics', 'com.android.systemui']
samples = []
for part in re.split(r'^=== sample=', text, flags=re.M)[1:]:
    temp = re.search(r'^  temperature: (\d+)', part, re.M)
    wake = re.search(r'^Wake Locks: size=(\d+)', part, re.M)
    samples.append({
        'number': int(part.split(' ', 1)[0]),
        'epoch': int(re.search(r'epoch=(\d+)', part)[1]),
        'boot_id': re.search(r'^boot_id=(.*)$', part, re.M)[1].strip(),
        'pids': {name: re.search(r'^' + re.escape(name) + r'=(.*)$', part, re.M)[1].strip() for name in names},
        'enforcing': 'boot_completed=1 selinux=Enforcing' in part,
        'temperature_c': int(temp[1]) / 10 if temp else None,
        'wake_lock_count': int(wake[1]) if wake else None,
        'partial_wakelocks': re.findall(r'^.*PARTIAL_WAKE_LOCK.*$', part, re.M),
        'cgroups': re.findall(r'^\w+_cgroup=.*$', part, re.M),
    })
start_wall = re.search(r'^start_wall=(\d{4})-(\d\d-\d\d) ([\d:]+)', text, re.M)
end_wall = re.search(r'^end_wall=(\d{4})-(\d\d-\d\d) ([\d:]+)', text, re.M)
lower, upper = start_wall[2] + ' ' + start_wall[3], end_wall[2] + ' ' + end_wall[3]
if upper < lower:
    raise SystemExit('Wall clock crossed year or moved backwards; manual review required')
rows = []
log_path = out / 'logcat.txt'
if (out / 'live-logcat.txt').is_file():
    if not (out / 'stream-done').is_file():
        raise SystemExit('Attached log stream incomplete')
    log_path = out / 'live-logcat.txt'
for line in log_path.read_text(errors='replace').splitlines():
    match = re.match(r'(\d\d-\d\d)\s+([\d:.]+)\s+(\d+)\s+(\d+)\s+([VDIWEF])\s+([^:]+):\s?(.*)', line)
    if not match or match[6].strip() == 'adbd':
        continue
    rows.append({'stamp': match[1] + ' ' + match[2][:8], 'pid': int(match[3]),
                 'tag': match[6].strip(), 'level': match[5], 'message': match[7], 'line': line})
runtime = [row for row in rows if lower <= row['stamp'] <= upper]
fault = re.compile(r'retry|restarting|waiting for|cannot connect|lost connection|fatal|abort|died|crash|could not find', re.I)
family = re.compile(r'fabric_crypto|fkeymaster|TUI|Teegris|SecImsServiceConnector|IpcDispatcher|SatsServiceData|AT_Distributor|sec\.android\.hardware\.face|sec\.android\.hardware\.bluetooth|com\.samsung\.android\.nfc|com\.android\.nfc', re.I)
backend = [row for row in runtime if family.search(row['tag'] + ' ' + row['message']) and fault.search(row['message'])]
cpuset = [row for row in rows if '/dev/cpuset/' in row['message'] and re.search(r'failed|couldn.t|permission denied', row['message'], re.I)]
java = [row for row in runtime if row['tag'] == 'AndroidRuntime' and row['message'].startswith('FATAL EXCEPTION')]
native = [row for row in runtime if re.search(r'Fatal signal \d+|(?<!>)>>> [^<>]+ <<<(?!>)|CANNOT LINK EXECUTABLE', row['message'])]
stable = bool(samples) and all(sample['pids'] == samples[0]['pids'] and all(sample['pids'].values()) for sample in samples)
temps = [s['temperature_c'] for s in samples if s['temperature_c'] is not None]
wakes = [s['wake_lock_count'] for s in samples if s['wake_lock_count'] is not None]
errors = collections.Counter(row['tag'] for row in runtime if row['level'] in 'EF')
review = {
    'duration_seconds': end-start, 'sample_count': len(samples),
    'samples_contiguous': [s['number'] for s in samples] == list(range(32)),
    'core_pids_stable': stable, 'pids': samples[0]['pids'] if samples else {},
    'boot_id_stable': bool(samples) and len({s['boot_id'] for s in samples}) == 1,
    'selinux_enforcing_all': bool(samples) and all(s['enforcing'] for s in samples),
    'battery_temperature_c_min': min(temps) if temps else None,
    'battery_temperature_c_max': max(temps) if temps else None,
    'battery_temperature_c_final': temps[-1] if temps else None,
    'java_fatal_count': len(java), 'native_fatal_candidates': native,
    'targeted_backend_fault_candidates': backend,
    'runtime_cpuset_failures': [row for row in cpuset if lower <= row['stamp'] <= upper],
    'boot_cpuset_failures': [row for row in cpuset if row['stamp'] < lower],
    'runtime_error_tags': errors.most_common(20),
    'wakelock_count_range': [min(wakes), max(wakes)] if wakes else None,
    'partial_wakelock_samples': [s for s in samples if s['partial_wakelocks']],
    'cgroup_samples': [{'number': s['number'], 'values': s['cgroups']} for s in samples],
    'log_first': min((r['stamp'] for r in rows), default=None),
    'log_last': max((r['stamp'] for r in rows), default=None),
    'runtime_window': [lower, upper],
    'log_source': log_path.name,
    'log_covers_start': bool(rows and min(row['stamp'] for row in rows) <= lower),
    'limits': 'USB-connected Settings/HOME exercise; not idle battery, all hardware, or sustained phonefarm load qualification. Wakelock candidates require manual review. No blanket zero-warning claim.',
}
review['core_soak_pass'] = (end-start >= 900 and review['samples_contiguous'] and stable
                           and review['boot_id_stable'] and review['selinux_enforcing_all']
                           and not java and not native and not backend
                           and not review['runtime_cpuset_failures'] and review['log_covers_start'])
(out / 'review.json').write_text(json.dumps(review, indent=2))
print(json.dumps({k:v for k,v in review.items() if k not in ('cgroup_samples', 'partial_wakelock_samples')}, indent=2))
