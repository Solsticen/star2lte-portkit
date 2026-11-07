"""Reconstruct a release tree from build files and explicit accepted OS patches.

Never copies raw filesystem blocks, user partitions, or protected device state.
The accepted OS image is a compatibility-patch reference, not the output image.
"""
from pathlib import Path
import hashlib, json, os, re, shutil, stat, struct, subprocess

K=Path('/home/mkla1111/s9-port-build/port-kit')
U=K/'workspace/un1ca'
R=K/'workspace/universal-fn'
A=K/'workspace/fresh-g965n'
W=U/'out/target/star2lte/work_dir'
R.mkdir(exist_ok=True)
for name in ('tree','reference','configs','patches','images','payload','out'):
    (R/name).mkdir(exist_ok=True)
assert os.geteuid()==0, 'Root required to inspect exact OS metadata'

# Device-specific markers remain outside Git; fail closed if they are unavailable.
_marker_file = K/'private/device-markers.txt'
DEVICE_MARKERS = tuple(line.strip() for line in _marker_file.read_bytes().splitlines() if line.strip())
if len(DEVICE_MARKERS) != 3 or any(len(marker) < 8 for marker in DEVICE_MARKERS):
    raise RuntimeError('Restore private/device-markers.txt with the three original device markers')

def sha(p):
    h=hashlib.sha256()
    with p.open('rb') as f:
        while b:=f.read(8*1024*1024):h.update(b)
    return h.hexdigest()

def run(*args):subprocess.run(list(map(str,args)),check=True)

def scan(root, partition):
    rows={}
    for p in [root,*sorted(root.rglob('*'))]:
        rel=str(p.relative_to(root))
        if rel=='lost+found' or rel.startswith('lost+found/'):
            continue
        st=p.lstat()
        kind=stat.S_IFMT(st.st_mode)
        assert kind in (stat.S_IFDIR,stat.S_IFREG,stat.S_IFLNK), (partition,rel,'special inode')
        row={'kind':kind,'uid':st.st_uid,'gid':st.st_gid,'mode':stat.S_IMODE(st.st_mode)}
        row['selinux']=os.getxattr(p,'security.selinux',follow_symlinks=False).rstrip(b'\0').decode()
        if kind==stat.S_IFREG:row.update(size=st.st_size,sha256=sha(p))
        if kind==stat.S_IFLNK:row['link']=os.readlink(p)
        if 'security.capability' in os.listxattr(p,follow_symlinks=False):
            b=os.getxattr(p,'security.capability',follow_symlinks=False)
            words=struct.unpack('<'+'I'*(len(b)//4),b)
            assert words[0]>>24 in (2,3) and words[2]==0 and words[4]==0,(partition,rel,'unsupported capability')
            row['capability']=(words[3]<<32)|words[1]
            row['capability_hex']=b.hex()
        rows[rel]=row
    return rows

def identity(part,rel,data):
    if not rel.endswith('build.prop'):return data
    text=data.decode()
    if part in ('vendor','odm'):
        text='\n'.join(line.replace('SM-G965N','SM-G965F').replace('star2lteks','star2ltexx') if line.startswith('ro.product.') else line for line in text.splitlines())+'\n'
    else:text=text.replace('SM-G965N','SM-G965F').replace('star2lteks','star2ltexx')
    return text.encode()

manifest=json.loads((A/'build-manifest.json').read_text())
changes=[]; inventories={}; mounted=[]
try:
    for part in ('system','vendor','odm'):
        image=A/'images'/(part+'.img')
        assert sha(image)==manifest['payloads'][part]['sha256']
        mount=R/'reference'/part;mount.mkdir(exist_ok=True)
        run('mount','-o','loop,ro,noload',image,mount);mounted.append(mount)
        rows=scan(mount,part)
        # Root mount placeholders must be empty; never ingest live partition state.
        if part=='system':
            for name in ('data','metadata','efs','omr','cache','persist','mnt','proc','sys','dev','storage'):
                path=mount/name
                if path.is_dir() and not path.is_symlink():
                    assert not list(path.iterdir()), 'Nonempty private/runtime placeholder: '+name
        dest=R/'tree'/part
        assert not dest.exists(), 'Use a new task tree; do not mutate earlier release'
        run('cp','-a','--reflink=auto',W/part,dest)
        sourcepaths={str(p.relative_to(dest)) for p in dest.rglob('*')}
        for rel in sorted(sourcepaths-set(rows),key=lambda s:s.count('/'),reverse=True):
            p=dest/rel
            if p.is_dir() and not p.is_symlink():p.rmdir()
            else:p.unlink()
            changes.append({'partition':part,'path':rel,'operation':'remove','source':'build tree'})
        for rel,row in rows.items():
            if rel=='.':continue
            src=mount/rel;p=dest/rel
            if row['kind']==stat.S_IFDIR:
                p.mkdir(parents=True,exist_ok=True);continue
            p.parent.mkdir(parents=True,exist_ok=True)
            if row['kind']==stat.S_IFLNK:
                if p.is_symlink() and os.readlink(p)==row['link']:continue
                if p.exists() or p.is_symlink():p.unlink()
                p.symlink_to(row['link']);changes.append({'partition':part,'path':rel,'operation':'symlink','target':row['link']});continue
            data=identity(part,rel,src.read_bytes())
            expected=hashlib.sha256(data).hexdigest()
            before=sha(p) if p.is_file() and not p.is_symlink() else None
            if before!=expected:
                patch=R/'patches'/part/rel;patch.parent.mkdir(parents=True,exist_ok=True);patch.write_bytes(data)
                if p.is_symlink():p.unlink()
                p.write_bytes(data)
                changes.append({'partition':part,'path':rel,'operation':'replace','before':before,'sha256':expected,'source':'accepted OS compatibility patch'})
            row['sha256']=expected
            # No source private identifiers may be baked into textual release files.
            if len(data)<8*1024*1024:
                for marker in DEVICE_MARKERS:
                    assert marker not in data, 'Device identifier in release file: '+part+'/'+rel
        inventories[part]=rows
        fs=[];contexts=[]
        for rel,row in rows.items():
            entry='' if rel=='.' else (rel if part=='system' else part+'/'+rel)
            full='/' if rel=='.' and part=='system' else ('/'+part if rel=='.' else ('/'+rel if part=='system' else '/'+part+'/'+rel))
            fs.append(f"{entry} {row['uid']} {row['gid']} {row['mode']:o} capabilities=0x{row.get('capability',0):x}")
            contexts.append(re.escape(full)+' '+row['selinux'])
        # e2fsdroid creates lost+found even though no source contents are ingested.
        fs.append(('lost+found' if part=='system' else part+'/lost+found')+' 0 0 700 capabilities=0x0')
        contexts.append(re.escape('/lost+found' if part=='system' else '/'+part+'/lost+found')+' '+rows['.']['selinux'])
        (R/'configs'/('fs_config-'+part)).write_text('\n'.join(fs)+'\n')
        (R/'configs'/('file_context-'+part)).write_text('\n'.join(contexts)+'\n')
finally:
    for mount in reversed(mounted):run('umount',mount)
(R/'file-inventory.json').write_text(json.dumps(inventories,indent=2))
(R/'compatibility-patches.json').write_text(json.dumps(changes,indent=2))
result={'schema':1,'source':'Firmware-derived UN1CA build tree plus hash-locked accepted OS compatibility patches',
        'raw_snapshot_blocks_in_release':False,'userdata_included':False,'protected_state_included':False,
        'private_placeholders_empty':True,'source_device_identifier_scan':'PASS for bounded file scan',
        'accepted_image_inputs':{p:manifest['payloads'][p]['sha256'] for p in ('system','vendor','odm')},
        'file_counts':{p:len(rows) for p,rows in inventories.items()},'patch_operations':len(changes),
        'boot_source':'Source-built EUR/KOR kernel and accepted OS ramdisk; no device state',
        'clean_full_un1ca_source_rebuild':False,'status':'TREE_STAGED_NOT_RELEASED'}
(R/'provenance.json').write_text(json.dumps(result,indent=2))
print(json.dumps(result,indent=2),flush=True)
