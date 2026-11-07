"""Check members in the offline service/SDK/original client combination."""
from pathlib import Path
import re, json, argparse
parser = argparse.ArgumentParser()
parser.add_argument('--sdk', choices=['s9', 's10'], default='s9')
parser.add_argument('--service', choices=['v1', 'v2'], default='v1')
args = parser.parse_args()
k = Path('/home/mkla1111/s9-port-build/port-kit')
framework = k/'inspect'/('framework-s10-kg-sdk-candidate' if args.sdk == 's10' else 'framework-legacy-kg-candidate')
service = k/'inspect'/('services-legacy-kg-v2-candidate' if args.service == 'v2' else 'services-legacy-kg-candidate')
roots = [framework,
         service,
         k/'inspect/connectivity-kg-api/decoded', k/'inspect/kg-knoxsdk-api',
         k/'inspect/g965-kg-client']
roots += list((k/'inspect/kg-boot-api').glob('*'))
classes = {}
for root in roots:
    for p in root.glob('smali*/**/*.smali'):
        text = p.read_text()
        desc = re.search(r'^\.class[^\n]* (L[^;]+;)$', text, re.M)
        if not desc: continue
        parent = re.search(r'^\.super (L[^;]+;)', text, re.M)
        classes[desc[1]] = {
            'methods': set(re.findall(r'^\.method[^\n]* (\S+\([^\n]*\)\S+)$', text, re.M)),
            'fields': set(re.findall(r'^\.field[^\n]*? (\S+:[^\s=]+)', text, re.M)),
            'supers': ([parent[1]] if parent else []) + re.findall(r'^\.implements (L[^;]+;)', text, re.M),
            'path': p}

def resolve(desc, member, kind, visited=None):
    visited = set() if visited is None else visited
    if desc in visited: return False
    visited.add(desc)
    entry = classes.get(desc)
    if not entry: return False
    if member in entry[kind]: return True
    if member.startswith('<init>'): return False
    return any(resolve(parent, member, kind, visited) for parent in entry['supers'])

selected = list(service.glob('smali*/com/samsung/android/knoxguard/service/legacy/**/*.smali'))
selected += list(framework.glob('smali*/com/samsung/android/service/RemoteLockControl/KnoxGuard/*.smali'))
selected += list((k/'inspect/g965-kg-client').glob('smali*/**/*.smali'))
missing_methods, missing_fields, unknown_classes = {}, {}, set()
seen = {'methods':set(), 'fields':set()}
for p in selected:
    text = p.read_text()
    references = {
        'methods': re.findall(r'^\s*invoke-[^\n]* (L[^;\s]+;)->([^\s]+\([^\s]*\)[^\s,]+)', text, re.M),
        'fields': re.findall(r'^\s*[si](?:get|put)[^\n]* (L[^;\s]+;)->([^\s]+:[^\s,]+)', text, re.M)}
    for kind, refs in references.items():
        for desc, member in refs:
            seen[kind].add((desc,member))
            if desc.startswith(('Landroid/icu/','Lorg/')) and desc not in classes: continue
            if desc not in classes: unknown_classes.add(desc)
            if not resolve(desc,member,kind):
                missing = missing_methods if kind == 'methods' else missing_fields
                key = desc+'->'+member
                locations = missing.setdefault(key,[])
                rel = str(p.relative_to(k))
                if rel not in locations: locations.append(rel)
result = {'status':'STATIC_MEMBER_AUDIT_NOT_RUNTIME_NOT_FOR_FLASH', 'indexed_classes':len(classes),
          'checked_component_classes':len(selected), 'unique_methods':len(seen['methods']),
          'unique_fields':len(seen['fields']), 'missing_methods':missing_methods,
          'missing_fields':missing_fields, 'unknown_external_classes':sorted(unknown_classes),
          'limits':['No member access flag validation','Some ICU/APEX classes outside index',
                    'Reflection, Android receiver contracts, user data and secure backend runtime are separate gates']}
result['sdk_snapshot'] = str(framework)
result['service_snapshot'] = str(service)
report = 's10-kg-paired-member-audit.json' if args.sdk == 's10' else 'legacy-kg-paired-member-audit.json'
if args.service == 'v2': report = report.replace('kg-', 'kg-v2-', 1)
(k/'inspect'/report).write_text(json.dumps(result,indent=2)+'\n')
print('INDEXED',len(classes),'SELECTED',len(selected),'MISSING_METHODS',len(missing_methods),'MISSING_FIELDS',len(missing_fields))
for heading, refs in [('METHODS',missing_methods),('FIELDS',missing_fields)]:
    print(heading)
    for ref in refs: print(ref)
