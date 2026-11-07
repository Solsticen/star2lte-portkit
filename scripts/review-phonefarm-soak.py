"""Summarize actual soak evidence, excluding the assistant's adbd command text."""
from pathlib import Path
import collections, gzip, json, re, sys, tarfile

R=Path(sys.argv[1])
with tarfile.open(R/'snapshots.tgz','r:gz') as archive:
    for item in archive:
        assert item.isfile() and '/' not in item.name and '\\' not in item.name
        (R/item.name).write_bytes(archive.extractfile(item).read())
rows=[]
for line in gzip.decompress((R/'runtime.log.gz').read_bytes()).decode(errors='replace').splitlines():
    match=re.match(r'(\S+)\s+(\S+)\s+(\d+)\s+(\d+)\s+([VDIWEF])\s+([^:]+):\s?(.*)',line)
    if match and match[6].strip()!='adbd':
        rows.append({'date':match[1],'time':match[2],'pid':match[3],
                     'level':match[5],'tag':match[6].strip(),'message':match[7]})
states=[]
for file in sorted(R.glob('state-*.txt'),key=lambda p:int(p.stem.split('-')[1])):
    text=file.read_text()
    temp=re.search(r'^  temperature: (\d+)',text,re.M)
    ids={name:re.findall('^'+re.escape(name)+'=(.*)$',text,re.M) for name in
         ['system_server','com.android.systemui','keystore2','surfaceflinger']}
    states.append({'file':file.name,'elapsed':int(re.search(r'ELAPSED_SECONDS=(\d+)',text)[1]),
                   'temperature_c':int(temp[1])/10 if temp else None,'critical_pids':ids,
                   'partial_wakelocks':re.findall(r'^.*PARTIAL_WAKE_LOCK.*$',text,re.M),
                   'enforcing':'\nEnforcing\n' in text})
terms=['shared_secret_negotiation','SatsServiceData','RILClient','AT_Distributor',
       'SecImsServiceConnector','IpcDispatcher','fabric_crypto','JobScheduler.Background',
       'Moneta::SecureStorage','/sys/power/cstate_control']
counts={term:sum(term in row['tag']+' '+row['message'] for row in rows) for term in terms}
errors=collections.Counter(row['tag'] for row in rows if row['level'] in 'EF')
messages=collections.Counter((row['tag'],re.sub(r'\b\d+\b','N',row['message']))
                            for row in rows if row['level'] in 'EF')
crashes=[row for row in rows if row['tag']=='AndroidRuntime' and row['message'].startswith('FATAL EXCEPTION')]
critical_stable=bool(states) and all(s['critical_pids']==states[0]['critical_pids'] for s in states)
duration=states[-1]['elapsed'] if states else 0
review={'status':(R/'status.txt').read_text().strip(),'seconds':duration,'samples':len(states),
        'critical_stable':critical_stable,'enforcing_all':all(s['enforcing'] for s in states),
        'java_crashes':len(crashes),'keyword_counts':counts,'temperatures_c':[s['temperature_c'] for s in states],
        'wakelock_samples':[{'elapsed':s['elapsed'],'locks':s['partial_wakelocks']} for s in states],
        'error_tags':errors.most_common(20),
        'frequent_errors':[{'tag':tag,'message':message,'count':count} for (tag,message),count in messages.most_common(20)],
        'core_gate_pass':duration>=900 and critical_stable and not crashes and all(s['enforcing'] for s in states),
        'scope_note':'Core/targeted-consumer gates only. Ordinary app/background/native warnings must be assessed separately.'}
(R/'review.json').write_text(json.dumps(review,indent=2))
print(json.dumps(review,indent=2))
