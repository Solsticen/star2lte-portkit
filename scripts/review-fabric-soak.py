"""Review capture continuity and retain all candidate Fabric records for inspection."""
import json
from pathlib import Path
import re

out = Path('outputs/debug-20261005/rkp-fabric-fix/fabric-soak')
progress = json.loads((out / 'soak-progress.json').read_text(encoding='utf-8-sig'))
samples = progress['samples']
states = [sample.get('state', '').splitlines() for sample in samples]
valid_samples = all(sample.get('returncode') == 0 and len(state) == 6 and state[-1] == 'PORTKIT_SAMPLE_END'
                    and state[3] == '1' and state[4] == '' for sample, state in zip(samples, states))
boot_ids = sorted(set(state[1] for state in states if len(state) >= 2))
family = re.compile(r'fabric|fkeymaster|cryptod|knox.?matrix|KMX', re.I)
fault = re.compile(r'retry|retrying|restarting|restart.*service|waiting for|cannot connect|lost connection|fatal|abort|died|crash|Could not find', re.I)
inventory = []
for name in ['baseline-all-log.txt', 'live-all-log.txt']:
    path = out / name
    with path.open(encoding='utf-8-sig', errors='replace') as source:
        for number, line in enumerate(source, 1):
            if family.search(line):
                inventory.append({'file': name, 'line': number, 'text': line.rstrip(),
                                  'diagnostic_command': 'I adbd ' in line,
                                  'fault_candidate': bool(fault.search(line))})
(out / 'fabric-record-inventory.json').write_text(json.dumps(inventory, indent=2), encoding='utf-8')
candidates = [row for row in inventory if row['fault_candidate'] and not row['diagnostic_command']]
summary = {'capture_status': progress['status'], 'actual_seconds': progress.get('actual_seconds'),
           'samples': len(samples), 'sample_continuity_ok': valid_samples, 'boot_ids': boot_ids,
           'single_boot': len(boot_ids) == 1, 'first_uptime': states[0][2] if states else None,
           'last_uptime': states[-1][2] if states else None, 'fabric_related_records': len(inventory),
           'fault_candidates_requiring_manual_review': candidates,
           'verdict': 'MANUAL_REVIEW_REQUIRED',
           'limits': 'Logged and sampled window only. No assertion about untriggered cloud/account/E2EE flows. Candidate includes normal process reclamation, diagnostic service queries and all KMX jobs.'}
(out / 'soak-review.json').write_text(json.dumps(summary, indent=2), encoding='utf-8')
print(json.dumps({key: value for key, value in summary.items() if key != 'fault_candidates_requiring_manual_review'}, indent=2))
print('fault_candidate_count=' + str(len(candidates)))
