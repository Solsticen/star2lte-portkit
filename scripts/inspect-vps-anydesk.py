from pathlib import Path
import subprocess,json,re,os
subprocess.run(['ps','-C','anydesk','-o','pid,ppid,user,stat,wchan:25,etime,args'],check=False)
for x in ('/etc/anydesk/system.conf','/home/mkla1111/.anydesk/system.conf','/home/mkla1111/.Xauthority'):
 p=Path(x)
 if p.exists():
  s=p.stat();print('FILE',x,'uid',s.st_uid,'mode',oct(s.st_mode&0o777))
  if p.name=='system.conf':
   for line in p.read_text(errors='replace').splitlines():
    if line.startswith('ad.anynet.id='):print('PUBLIC_ID',x,line.split('=',1)[1])
 else:print('MISSING',x)
