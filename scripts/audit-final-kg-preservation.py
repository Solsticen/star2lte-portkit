from pathlib import Path
import re
R=Path('/home/mkla1111/s9-port-build/port-kit/inspect/phonefarm-consistency')
A=R/'services-current-smali/smali_classes2/com/samsung/android/knoxguard'
B=R/'services-final-audit/smali_classes2/com/samsung/android/knoxguard'
assert sorted(p.relative_to(A) for p in A.rglob('*.smali'))==sorted(p.relative_to(B) for p in B.rglob('*.smali'))
def normalize(s):return '\n'.join(l.strip() for l in s.splitlines() if l.strip() and not l.strip().startswith(('#','.line','.source')))
diffs=[]
for p in A.rglob('*.smali'):
 if normalize(p.read_text())!=normalize((B/p.relative_to(A)).read_text()):diffs.append(str(p.relative_to(A)))
print('KG_NORMALIZED_SMALI_DIFFERENCES',diffs)
assert not diffs
