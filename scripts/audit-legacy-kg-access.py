"""Static member access audit of the offline KG pair; does not execute KG."""
from pathlib import Path
import json
import re
import argparse

k = Path('/home/mkla1111/s9-port-build/port-kit')
parser = argparse.ArgumentParser()
parser.add_argument('--sdk', choices=['s9', 's10'], default='s9')
parser.add_argument('--service', choices=['v1', 'v2'], default='v1')
args = parser.parse_args()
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
        content = p.read_text()
        m = re.search(r'^\.class\s+(?:(.*?)\s+)?(L[^;]+;)$', content, re.M)
        if not m:
            continue
        supers = re.findall(r'^\.(?:super|implements) (L[^;]+;)', content, re.M)
        methods = {name: set((flags or '').split()) for flags, name in re.findall(
            r'^\.method\s+(?:(.*?)\s+)?(\S+\([^\n]*\)\S+)$', content, re.M)}
        fields = {name: set((flags or '').split()) for flags, name in re.findall(
            r'^\.field\s+(?:(.*?)\s+)?(\S+:[^\s=]+)', content, re.M)}
        classes[m[2]] = {'flags': set((m[1] or '').split()), 'supers': supers,
                         'methods': methods, 'fields': fields, 'path': p}

def resolve(desc, member, kind, seen=None):
    seen = set() if seen is None else seen
    if desc in seen or desc not in classes:
        return None
    seen.add(desc)
    entry = classes[desc]
    if member in entry[kind]:
        return desc, entry[kind][member]
    if member.startswith('<init>'):
        return None
    for parent in entry['supers']:
        found = resolve(parent, member, kind, seen)
        if found:
            return found
    return None

def package(desc):
    return desc.rsplit('/', 1)[0]

def subtype(desc, parent, seen=None):
    if desc == parent:
        return True
    seen = set() if seen is None else seen
    if desc in seen or desc not in classes:
        return False
    seen.add(desc)
    return any(subtype(s, parent, seen) for s in classes[desc]['supers'])

selected = list(service.glob(
    'smali*/com/samsung/android/knoxguard/service/legacy/**/*.smali'))
selected += list(framework.glob(
    'smali*/com/samsung/android/service/RemoteLockControl/KnoxGuard/*.smali'))
selected += list((k/'inspect/g965-kg-client').glob('smali*/**/*.smali'))
issues = []
checked = 0
for p in selected:
    content = p.read_text()
    caller = re.search(r'^\.class[^\n]* (L[^;]+;)$', content, re.M)[1]
    for line_no, line in enumerate(content.splitlines(), 1):
        m = re.search(r'^\s*(invoke-[\w/-]+|[si](?:get|put)[\w/-]*) .*?'
                      r'(L[^;\s]+;)->([^\s,]+)', line)
        if not m:
            continue
        opcode, owner, member = m.groups()
        kind = 'methods' if opcode.startswith('invoke-') else 'fields'
        found = resolve(owner, member, kind)
        if not found:
            continue  # Missing members are reported by the separate closure audit.
        checked += 1
        decl, flags = found
        problems = []
        if 'public' not in classes[owner]['flags'] and package(caller) != package(owner):
            problems.append('referenced class is not public')
        if 'private' in flags and caller != decl:
            problems.append('private member in another class')
        elif not flags.intersection({'public', 'private', 'protected'}):
            if package(caller) != package(decl):
                problems.append('package member outside declaring package')
        elif 'protected' in flags and package(caller) != package(decl):
            if not subtype(caller, decl):
                problems.append('protected member outside package/subclass')
        static_opcode = opcode.startswith(('invoke-static', 'sget', 'sput'))
        if static_opcode != ('static' in flags):
            problems.append('static/instance opcode mismatch')
        if problems:
            issues.append({'path': str(p.relative_to(k)), 'line': line_no,
                           'caller': caller, 'reference': owner+'->'+member,
                           'declaring_class': decl, 'issues': problems})
result = {'status': 'STATIC_ACCESS_AUDIT_NOT_RUNTIME_NOT_FOR_FLASH',
          'indexed_classes': len(classes), 'selected_classes': len(selected),
          'checked_resolved_references': checked, 'issues': issues,
          'limits': ['Protected receiver object constraints require verifier/runtime checks',
                     'No reflection, hidden API, receiver contract or secure backend validation']}
result['sdk_snapshot'] = str(framework)
result['service_snapshot'] = str(service)
report = 's10-kg-access-audit.json' if args.sdk == 's10' else 'legacy-kg-access-audit.json'
if args.service == 'v2': report = report.replace('kg-', 'kg-v2-', 1)
(k/'inspect'/report).write_text(json.dumps(result, indent=2)+'\n')
print('ACCESS_CHECKED', checked, 'ISSUES', len(issues))
for issue in issues[:30]:
    print(json.dumps(issue))
