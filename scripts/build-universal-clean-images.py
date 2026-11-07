"""Create new ext4 filesystems from the audited tree and verify every OS inode."""
from pathlib import Path
import gzip, hashlib, json, os, re, shutil, stat, struct, subprocess, uuid
K=Path('/home/mkla1111/s9-port-build/port-kit');U=K/'workspace/un1ca';R=K/'workspace/universal-fn'
T=U/'out/tools/bin'
assert os.geteuid()==0
inventory=json.loads((R/'file-inventory.json').read_text())
sizes={'system':9961472000,'vendor':1363148800,'odm':734003200}
os.environ['PATH']=str(T)+os.pathsep+os.environ['PATH']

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

def run(*args):
    print('RUN',str(args[0]),str(args[-1]),flush=True)
    subprocess.run(list(map(str,args)),check=True)

def verify(root, rows):
    paths={str(p.relative_to(root)) for p in [root,*root.rglob('*')] if 'lost+found' not in p.relative_to(root).parts}
    assert paths==set(rows),('path mismatch',sorted(paths-set(rows)),sorted(set(rows)-paths))
    for rel,row in rows.items():
        p=root/rel;st=p.lstat()
        assert (stat.S_IFMT(st.st_mode),st.st_uid,st.st_gid,stat.S_IMODE(st.st_mode))==(row['kind'],row['uid'],row['gid'],row['mode']),('metadata',rel)
        assert os.getxattr(p,'security.selinux',follow_symlinks=False).rstrip(b'\0').decode()==row['selinux'],('label',rel)
        if row['kind']==stat.S_IFREG:assert sha(p)==row['sha256'],('content',rel)
        if row['kind']==stat.S_IFLNK:assert os.readlink(p)==row['link'],('link',rel)
        actual=os.getxattr(p,'security.capability',follow_symlinks=False).hex() if 'security.capability' in os.listxattr(p,follow_symlinks=False) else None
        assert actual==row.get('capability_hex'),('capability',rel,actual,row.get('capability_hex'))

record=json.loads((R/'provenance.json').read_text());payloads={}
for part,size in sizes.items():
    image=R/'images'/(part+'.img');assert not image.exists()
    # A new filesystem, fresh UUID/hash seed and zero-backed free space. No
    # source superblock, journal, deleted file blocks or filesystem UUID copied.
    fsuuid=str(uuid.uuid5(uuid.NAMESPACE_URL,'portkit/universal-fn/20261007/'+part))
    seed=str(uuid.uuid5(uuid.NAMESPACE_URL,'portkit/universal-fn/dirhash/'+part))
    run(T/'mkuserimg_mke2fs',R/'tree'/part,image,'ext4','/' if part=='system' else '/'+part,str(size),
        '-j','0','-T','1791327600','-C',R/'configs'/('fs_config-'+part),'-L',part,
        '-i',str(max(4096,len(inventory[part])*3)),'-M','0','-I','256','-U',fsuuid,'-S',seed,
        R/'configs'/('file_context-'+part))
    run('e2fsck','-fn',image)
    mount=R/'reference'/part
    run('mount','-o','loop,ro,noload',image,mount)
    try:verify(mount,inventory[part])
    finally:run('umount',mount)
    payloads[part]={'size':size,'sha256':sha(image),'uuid':fsuuid,'inode_metadata_verification':'PASS'}
    print('CLEAN_IMAGE_VERIFIED',part,payloads[part]['sha256'],flush=True)

# Reuse the exact accepted OS ramdisk and header, not any user device state.
template=(K/'workspace/fresh-g965n/input/boot.img').read_bytes()
assert hashlib.sha256(template).hexdigest()=='421a6682e7e6327d960eff26914483f5d45fa475d98c2e6da3695e3e290b18d3'
fields=struct.unpack_from('<10I',template,8);page=fields[7]
assert template[:8]==b'ANDROID!' and page==2048 and fields[4]==0
align=lambda n:(n+page-1)//page*page
ramdisk=template[page+align(fields[0]):page+align(fields[0])+fields[2]]
expanded=gzip.decompress(ramdisk)
for marker in DEVICE_MARKERS:
    assert marker not in expanded, 'Device identifier in BOOT ramdisk'
assert expanded[:6] in (b'070701',b'070702')
offset=0;ramdisk_paths=[]
while offset<len(expanded):
    header=expanded[offset:offset+110];assert header[:6] in (b'070701',b'070702')
    values=[int(header[6+i*8:14+i*8],16) for i in range(13)]
    length=values[11];size=values[6]
    name=expanded[offset+110:offset+110+length].rstrip(b'\0').decode()
    if name=='TRAILER!!!':break
    assert not name.startswith('/') and '..' not in Path(name).parts
    assert not re.search(r'(^|/)(efs|persist|frp|userdata|keystore)(/|$)',name,re.I),(name,'private ramdisk content')
    ramdisk_paths.append(name)
    offset=((offset+110+length+3)//4)*4
    offset=((offset+size+3)//4)*4
boots={}
for model,dirname,machine in [('SM-G965F','s9-kernel-out-diag2','MACH_EXYNOS9810_STAR2LTE_EUR_OPEN'),('SM-G965N','s9-kernel-out-fresh-g965n','MACH_EXYNOS9810_STAR2LTE_KOR')]:
    build=Path('/home/mkla1111')/dirname
    kernel=(build/'arch/arm64/boot/Image').read_bytes()
    dtb=(build/'arch/arm64/boot/dtb.img').read_bytes()
    config=(build/'.config').read_bytes()
    embedded=gzip.decompress(kernel[kernel.index(b'IKCFG_ST')+8:kernel.index(b'IKCFG_ED')])
    assert embedded==config and ('CONFIG_'+machine+'=y\n').encode() in config
    assert b'CONFIG_KSU=y\n' not in config and b'CONFIG_ALWAYS_PERMISSIVE=y\n' not in config
    magic,version,count=struct.unpack_from('<3I',dtb)
    assert (magic,version)==(0x48425444,2)
    ranges=[]
    for i in range(count):
        row=struct.unpack_from('<8I',dtb,12+32*i)
        tree=dtb[row[5]:row[5]+row[6]]
        assert tree[:4]==b'\xd0\x0d\xfe\xed'
        ranges.append([row[3],row[4]])
    assert any(a<=26<=b for a,b in ranges)
    dtb=dtb.replace(b'androidboot.selinux=permissive',b'androidboot.selinux=enforcing ')
    assert b'androidboot.selinux=permissive' not in dtb
    header=bytearray(template[:page])
    struct.pack_into('<I',header,8,len(kernel));struct.pack_into('<I',header,40,len(dtb))
    h=hashlib.sha1()
    for data in (kernel,ramdisk,b'',dtb):h.update(data);h.update(struct.pack('<I',len(data)))
    header[576:608]=h.digest()+bytes(12)
    boot=bytes(header)
    for data in (kernel,ramdisk,dtb):boot+=data+bytes(align(len(data))-len(data))
    boot+=b'SEANDROIDENFORCE'
    assert len(boot)<57671680 and struct.unpack_from('<I',header,44)[0]>>25==16
    path=R/'payload'/('boot-'+model+'.img');path.write_bytes(boot)
    boots[model]={'size':len(boot),'sha256':sha(path),'kernel_sha256':hashlib.sha256(kernel).hexdigest(),
                  'config_sha256':hashlib.sha256(config).hexdigest(),'dtbh_revision_ranges':ranges}
    print('BOOT_VERIFIED',model,json.dumps(boots[model]),flush=True)
record.update(payloads=payloads,boots=boots,ramdisk_sha256=hashlib.sha256(ramdisk).hexdigest(),
              ramdisk_paths=ramdisk_paths,status='CLEAN_IMAGES_VERIFIED_NOT_FLASH_TESTED')
(R/'build-manifest.json').write_text(json.dumps(record,indent=2))
print('UNIVERSAL_CLEAN_IMAGES_READY',flush=True)
