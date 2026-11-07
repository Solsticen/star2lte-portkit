# Planned recovery follow-up generator. Actual phone init baseline must be pulled first.
from pathlib import Path
import re
root=Path('outputs/debug-20261006/phonefarm-consistency')
p=root/'baseline/system__etc__init__init.rilcommon.rc'
s=p.read_text(); disabled={'at_distributor','recover_radio'}
parts=re.split(r'(?=^(?:service|on|import)\s)',s,flags=re.M);out=[]
for part in parts:
 m=re.match(r'service\s+(\S+)',part)
 if m and m[1] in disabled:continue
 part=re.sub(r'^\s*(?:start|restart|stop|exec_start)\s+(?:at_distributor|recover_radio)\s*$', '# Phonefarm: factory/cellular consumer unsupported',part,flags=re.M)
 out.append(part)
(root/'payload/system__etc__init__init.rilcommon.rc').write_text(''.join(out),newline='\n')
