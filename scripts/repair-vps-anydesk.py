from pathlib import Path
import os,signal,time,subprocess,shutil
assert os.geteuid()==0
src=Path('/home/mkla1111/.anydesk');dst=Path('/etc/anydesk');backup=Path('/root/portkit-anydesk-backup-20261008')
assert not dst.exists(), 'Do not overwrite existing system AnyDesk configuration'
assert not backup.exists(), 'Use a new backup path'
for n in ('service.conf','system.conf','user.conf'):assert (src/n).is_file()
oldid=[x.split('=',1)[1] for x in (src/'system.conf').read_text().splitlines() if x.startswith('ad.anynet.id=')]
assert len(oldid)==1
backup.mkdir(mode=0o700)
# Credentials remain on this same host; never copy them into ROM/workspace artifacts.
for n in ('service.conf','system.conf','user.conf'):
 shutil.copyfile(src/n,backup/n);os.chmod(backup/n,0o600)
matched=[]
for d in Path('/proc').iterdir():
 if not d.name.isdigit():continue
 try:
  if d.stat().st_uid==1000 and (d/'exe').resolve()==Path('/usr/bin/anydesk'):
   matched.append(int(d.name));os.kill(int(d.name),signal.SIGTERM)
 except (FileNotFoundError,PermissionError,ProcessLookupError):pass
time.sleep(2)
for pid in matched:
 try:
  d=Path('/proc')/str(pid)
  if d.exists() and d.stat().st_uid==1000 and (d/'exe').resolve()==Path('/usr/bin/anydesk'):os.kill(pid,signal.SIGKILL)
 except (FileNotFoundError,PermissionError,ProcessLookupError):pass
dst.mkdir(mode=0o700)
for n in ('service.conf','system.conf','user.conf'):
 shutil.copyfile(backup/n,dst/n);os.chmod(dst/n,0o600)
subprocess.run(['systemctl','enable','--now','anydesk'],check=True)
time.sleep(3)
subprocess.run(['systemctl','status','anydesk','--no-pager','-l'],check=False)
envargs=['runuser','-u','mkla1111','--','env','DISPLAY=:0','XAUTHORITY=/home/mkla1111/.Xauthority','DBUS_SESSION_BUS_ADDRESS=unix:path=/run/user/1000/bus']
subprocess.Popen(envargs+['/usr/bin/anydesk'],stdin=subprocess.DEVNULL,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL,start_new_session=True)
time.sleep(2)
for option in ('--get-id','--get-status'):
 q=subprocess.run(envargs+['/usr/bin/anydesk',option],capture_output=True,text=True,timeout=12);print(option,q.stdout.strip(),q.stderr.strip())
print('PREVIOUS_PUBLIC_ID',oldid[0]);print('BACKUP_LOCAL_ROOT_ONLY',str(backup))
