from pathlib import Path
import re,json
k=Path('/home/mkla1111/s9-port-build/port-kit')
roots=[k/'inspect/framework-legacy-kg-candidate',k/'workspace/un1ca/out/target/star2lte/apktool/system/framework/services.jar',k/'inspect/connectivity-kg-api/decoded']
classes={}
pat=re.compile(r'^\.method[^\n]* (\S+\([^\n]*\)\S+)$',re.M)
for root in roots:
 for p in root.glob('smali*/**/*.smali'):
  t=p.read_text();m=re.search(r'^\.class[^\n]* (L[^;]+;)$',t,re.M)
  if not m:continue
  d=m[1];s=re.search(r'^\.super (L[^;]+;)',t,re.M)
  classes[d]={'methods':set(pat.findall(t)),'supers':([s[1]] if s else [])+re.findall(r'^\.implements (L[^;]+;)',t,re.M),'path':str(p)}
selected=[]
for p in (k/'inspect/g965-services-original').glob('smali*/com/samsung/android/knoxguard/service/**/*.smali'):
 selected.append(p)
for p in (k/'inspect/framework-legacy-kg-candidate').glob('smali*/com/samsung/android/service/RemoteLockControl/KnoxGuard/*.smali'):
 selected.append(p)
for p in selected:
 t=p.read_text();d=re.search(r'^\.class[^\n]* (L[^;]+;)$',t,re.M)[1];s=re.search(r'^\.super (L[^;]+;)',t,re.M)
 classes[d]={'methods':set(pat.findall(t)),'supers':([s[1]] if s else [])+re.findall(r'^\.implements (L[^;]+;)',t,re.M),'path':str(p)}
def resolve(d,m,seen=None):
 seen=set() if seen is None else seen
 if d in seen:return False
 seen.add(d)
 c=classes.get(d)
 if not c:return False
 if m in c['methods']:return True
 if m.startswith('<init>'):return False
 return any(resolve(s,m,seen) for s in c['supers'])
missing={};skipped=set();refs=set()
for p in selected:
 for d,m in re.findall(r'(L[^;\s]+;)->([^\s]+\([^\s]*\)[^\s]+)',p.read_text()):
  refs.add((d,m))
  if d.startswith(('Ljava/','Ljavax/','Lorg/','Lsun/','Landroid/icu/')):
   skipped.add(d);continue
  if not resolve(d,m):missing.setdefault(d+'->'+m,[]).append(str(p.relative_to(k)))
r={'status':'OFFLINE_MEMBER_COMPATIBILITY_AUDIT_NOT_RUNTIME','indexed_classes':len(classes),'legacy_component_classes':len(selected),'unique_method_references':len(refs),'missing_method_references':missing,'connectivity_APEX_included':True,'inheritance_followed':True,'limitations':['Standard Java/ICU classes omitted','No field-access, runtime permission or secure backend semantic validation','Modern KG service hooks and original-client data compatibility still outstanding']}
(k/'inspect/legacy-kg-member-audit-v2.json').write_text(json.dumps(r,indent=2)+'\n')
print('INDEXED',len(classes),'LEGACY_CLASSES',len(selected),'UNIQUE_METHOD_REFS',len(refs))
print(json.dumps(missing,indent=2))
