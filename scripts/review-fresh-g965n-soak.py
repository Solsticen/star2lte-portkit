"""Review measured fresh G965N soak; separate boot warnings from runtime."""
from pathlib import Path
import collections
import json
import re
import sys

out = Path(sys.argv[1])
text = (out / 'samples.txt').read_text(errors='replace')
start = int(re.search(r'^start_epoch=(\d+)', text, re.M)[1])
end = int(re.search(r'^end_epoch=(\d+)', text, re.M)[1])
sample_parts = re.split(r'^=== sample=', text, flags=re.M)[1:]
names = ['system_server', 'surfaceflinger', 'audioserver', 'cameraserver',
         'media.codec', 'netd', 'vold', 'keystore2']
samples = []
for part in sample_parts:
    samples.append({
        'number': int(part.split(' ', 1)[0]),
        'epoch': int(re.search(r'epoch=(\d+)', part)[1]),
        'pids': {name: re.search(r'^' + re.escape(name) + r'=(.*)$', part, re.M)[1].strip() for name in names},
        'enforcing': 'boot_completed=1 selinux=Enforcing' in part,
        'temperature_c': int(re.search(r'^  temperature: (\d+)', part, re.M)[1]) / 10,
        'partial_wakelocks': re.findall(r'^.*PARTIAL_WAKE_LOCK.*$', part, re.M),
        'wake_lock_count': int(re.search(r'^Wake Locks: size=(\d+)', part, re.M)[1]),
    })
start_wall = re.search(r'^start_wall=(\d{4})-(\d\d-\d\d) ([\d:]+)', text, re.M)
end_wall = re.search(r'^end_wall=(\d{4})-(\d\d-\d\d) ([\d:]+)', text, re.M)
lower, upper = start_wall[2] + ' ' + start_wall[3], end_wall[2] + ' ' + end_wall[3]
rows = []
for line in (out / 'logcat.txt').read_text(errors='replace').splitlines():
    match = re.match(r'(\d\d-\d\d)\s+([\d:.]+)\s+(\d+)\s+(\d+)\s+([VDIWEF])\s+([^:]+):\s?(.*)', line)
    if not match or match[6].strip() == 'adbd':
        continue
    stamp = match[1] + ' ' + match[2][:8]
    rows.append({'stamp': stamp, 'pid': int(match[3]), 'tag': match[6].strip(),
                 'level': match[5], 'message': match[7], 'line': line})
runtime = [row for row in rows if lower <= row['stamp'] <= upper]
fault = re.compile(r'retry|restarting|waiting for|cannot connect|lost connection|fatal|abort|died|crash|could not find', re.I)
family = re.compile(r'fabric_crypto|fkeymaster|TUI|Teegris|SecImsServiceConnector|IpcDispatcher|SatsServiceData|AT_Distributor|sec\.android\.hardware\.face|sec\.android\.hardware\.bluetooth|com\.samsung\.android\.nfc|com\.android\.nfc', re.I)
backend = [row for row in runtime if family.search(row['tag'] + ' ' + row['message']) and fault.search(row['message'])]
cpuset = [row for row in rows if '/dev/cpuset/' in row['message'] and re.search(r'failed|couldn.t|permission denied', row['message'], re.I)]
java = [row for row in runtime if row['tag'] == 'AndroidRuntime' and row['message'].startswith('FATAL EXCEPTION')]
native = [row for row in runtime if re.search(r'Fatal signal \d+|>>> .* <<<', row['message'])]
stable = all(sample['pids'] == samples[0]['pids'] and all(sample['pids'].values()) for sample in samples)
errors = collections.Counter(row['tag'] for row in runtime if row['level'] in 'EF')
review = {
    'duration_seconds': end-start, 'sample_count': len(samples),
    'samples_contiguous': [s['number'] for s in samples] == list(range(32)),
    'core_pids_stable': stable, 'pids': samples[0]['pids'],
    'selinux_enforcing_all': all(s['enforcing'] for s in samples),
    'battery_temperature_c_min': min(s['temperature_c'] for s in samples),
    'battery_temperature_c_max': max(s['temperature_c'] for s in samples),
    'battery_temperature_c_final': samples[-1]['temperature_c'],
    'java_fatal_count': len(java), 'native_fatal_candidates': native,
    'targeted_backend_fault_candidates': backend,
    'runtime_cpuset_failures': [row for row in cpuset if lower <= row['stamp'] <= upper],
    'boot_cpuset_failures': [row for row in cpuset if row['stamp'] < lower],
    'runtime_error_tags': errors.most_common(20),
    'wakelock_count_range': [min(s['wake_lock_count'] for s in samples), max(s['wake_lock_count'] for s in samples)],
    'partial_wakelock_samples': [s for s in samples if s['partial_wakelocks']],
    'log_first': rows[0]['stamp'] if rows else None,
    'log_last': rows[-1]['stamp'] if rows else None,
    'runtime_window': [lower, upper],
    'log_covers_start': bool(rows and min(row['stamp'] for row in rows) <= lower),
    'limits': 'Screen-on USB-connected exercise, not idle battery or sustained phonefarm load qualification. No blanket zero-warning claim.',
}
review['core_soak_pass'] = (end-start >= 900 and len(samples) == 32 and stable
                           and review['selinux_enforcing_all'] and not java and not native
                           and not backend and review['log_covers_start'])
(out / 'review.json').write_text(json.dumps(review, indent=2))
print(json.dumps(review, indent=2))
