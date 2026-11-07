"""Stage an isolated custom identity tree and early-boot uptime kernel fork."""
from pathlib import Path
import copy, datetime, hashlib, json, os, re, shutil, subprocess, time

K=Path('/home/mkla1111/s9-port-build/port-kit')
B=K/'workspace/universal-fn'; R=K/'workspace/custom-s947b-u720h-20261007'
SRC=Path('/home/mkla1111/s9-kernel-diagnostic')
NEW=Path('/home/mkla1111/s9-kernel-s947b-u720h-20261007')
assert os.geteuid()==0
assert not R.exists() and not NEW.exists(), 'Use isolated, new output paths'
assert json.loads((B/'out/release.json').read_text())['sha256']=='e5f54f2dc0e53d7a138545ad7126e0ecf612953ab980b1601cbf688c6d946333'
R.mkdir()
for name in ('tree','configs'):
    subprocess.run(['cp','-a','--reflink=auto',str(B/name),str(R/name)],check=True)
for name in ('reference','images','payload','out','patches'):
    (R/name).mkdir()
for part in ('system','vendor','odm'):(R/'reference'/part).mkdir()
(R/'out/bootstrap').mkdir()
shutil.copy2(B/'out/bootstrap/sgdisk-static',R/'out/bootstrap/sgdisk-static')
inventory=json.loads((B/'file-inventory.json').read_text())
provenance=json.loads((B/'provenance.json').read_text())
changes=[]
inc='PORTKIT_CUSTOM_S947B_U720H_20261007'
fingerprint=f'samsung/m2sxxx/m2s:16/BP2A.250605.031.A3/{inc}:userdebug/dev-keys'
epoch=int(time.time()); date=datetime.datetime.fromtimestamp(epoch,datetime.timezone.utc).strftime('%a %b %d %H:%M:%S UTC %Y')
def sha(data):return hashlib.sha256(data).hexdigest()
def edit(part,rel,new):
    p=R/'tree'/part/rel;old=p.read_bytes()
    if old==new:return
    row=inventory[part][rel]
    assert row['sha256']==sha(old)
    p.write_bytes(new);row.update(size=len(new),sha256=sha(new))
    patch=R/'patches'/part/rel;patch.parent.mkdir(parents=True,exist_ok=True);patch.write_bytes(new)
    changes.append({'partition':part,'path':rel,'before':sha(old),'after':sha(new),'operation':'custom identity'})

# Public namespaces only. Hardware vendor/ODM properties remain the actual S9+.
for rel in inventory['system']:
    if not rel.endswith('build.prop'):continue
    old=(R/'tree/system'/rel).read_text();lines=[]
    for line in old.splitlines():
        if '=' not in line:lines.append(line);continue
        key,value=line.split('=',1)
        match=re.fullmatch(r'ro\.product\.(?:(system|system_ext|product)\.)?(model|device|name|brand|manufacturer)',key)
        if match:value={'model':'SM-S947B','device':'m2s','name':'m2sxxx','brand':'samsung','manufacturer':'samsung'}[match[2]]
        public_build=key.startswith(('ro.build.','ro.system.build.','ro.system_ext.build.','ro.product.build.'))
        if public_build:
            if key.endswith('.fingerprint'):value=fingerprint
            elif key.endswith('.version.incremental'):value=inc
            elif key.endswith('.date.utc'):value=str(epoch)
            elif key.endswith('.date'):value=date
        if key=='ro.build.product':value='m2s'
        if key=='ro.build.flavor':value='m2sxxx-userdebug'
        if key=='ro.build.description':value=f'm2sxxx-userdebug 16 BP2A.250605.031.A3 {inc} dev-keys'
        if key=='ro.product.property_source_order':value='product,system_ext,system,vendor,odm'
        lines.append(key+'='+value)
    if rel=='system/build.prop':
        # Make explicit public fields independent of vendor/ODM source precedence.
        values={'ro.product.model':'SM-S947B','ro.product.device':'m2s','ro.product.name':'m2sxxx',
                'ro.product.brand':'samsung','ro.product.manufacturer':'samsung',
                'ro.product.marketname':'Galaxy S26+','ro.config.marketing_name':'Galaxy S26+',
                'ro.portkit.profile':'custom-s947b-u720h','ro.portkit.uptime_offset_seconds':'2592000'}
        keys=set(values)
        lines=[x for x in lines if x.split('=',1)[0] not in keys]
        lines += [k+'='+v for k,v in values.items()]
    edit('system',rel,('\n'.join(lines)+'\n').encode())

rel='system/etc/floating_feature.xml'
text=(R/'tree/system'/rel).read_text()
old='<SEC_FLOATING_FEATURE_SETTINGS_CONFIG_BRAND_NAME>Galaxy S9+</SEC_FLOATING_FEATURE_SETTINGS_CONFIG_BRAND_NAME>'
assert text.count(old)==1
edit('system',rel,text.replace(old,old.replace('Galaxy S9+','Galaxy S26+')).encode())

# No new paths or permission changes; existing fs_config/SELinux maps remain exact.
assert all(x['partition']=='system' for x in changes)
for part in ('vendor','odm'):
    for rel,row in inventory[part].items():
        if 'sha256' in row:assert sha((R/'tree'/part/rel).read_bytes())==row['sha256']
for key in ('ro.product.model=SM-S947B','ro.product.device=m2s','ro.product.name=m2sxxx'):
    assert key in (R/'tree/system/system/build.prop').read_text().splitlines()
(R/'file-inventory.json').write_text(json.dumps(inventory,indent=2))
(R/'identity-patches.json').write_text(json.dumps(changes,indent=2))
shutil.copy2(B/'compatibility-patches.json',R/'compatibility-patches.json')
profile={'id':'custom-s947b-u720h','public_model':'SM-S947B','public_device':'m2s','public_product':'m2sxxx',
         'marketing_name':'Galaxy S26+','fingerprint':fingerprint,'build_epoch':epoch,
         'physical_models':['SM-G965F','SM-G965N'],'uptime_offset_seconds':2592000,
         'uptime_policy':'constant early-kernel boot initialization; no per-device persistence',
         'hardware_properties_preserved':True,'runtime_validation':'NOT_RUN'}
(R/'profile.json').write_text(json.dumps(profile,indent=2))
provenance.update(baseline_release_sha256=json.loads((B/'out/release.json').read_text())['sha256'],
                  profile=profile,custom_identity_operations=len(changes),status='CUSTOM_TREE_STAGED')
(R/'provenance.json').write_text(json.dumps(provenance,indent=2))

# Copy the exact working tree including earlier compatibility patches, never
# modify the known-good kernel checkout or its existing build outputs.
subprocess.run(['cp','-a','--reflink=auto',str(SRC),str(NEW)],check=True)
config=NEW/'init/Kconfig';data=config.read_text()
assert 'config PORTKIT_BOOT_UPTIME_OFFSET_SECONDS' not in data
data+='''
config PORTKIT_BOOT_UPTIME_OFFSET_SECONDS
    int "Experimental PortKit initial uptime offset (seconds)"
    range 0 2592000
    default 0
    help
      Initialize monotonic, boottime and monotonic-raw timebases with a fixed
      offset during timekeeping initialization. Realtime and clock rate are
      unchanged. This is an experimental ROM profile; zero keeps normal boot.
'''
config.write_text(data)
clock=NEW/'kernel/time/timekeeping.c';before=clock.read_text();data=before
anchor='\ttk->raw_sec = 0;'
assert data.count(anchor)==1
data=data.replace(anchor,'\ttk->raw_sec = CONFIG_PORTKIT_BOOT_UPTIME_OFFSET_SECONDS;')
anchor='\tset_normalized_timespec64(&tmp, -boot.tv_sec, -boot.tv_nsec);\n\ttk_set_wall_to_mono(tk, tmp);'
assert data.count(anchor)==1
data=data.replace(anchor,'''\tset_normalized_timespec64(&tmp,
                -boot.tv_sec + CONFIG_PORTKIT_BOOT_UPTIME_OFFSET_SECONDS,
                -boot.tv_nsec);
\ttk_set_wall_to_mono(tk, tmp);
\tif (CONFIG_PORTKIT_BOOT_UPTIME_OFFSET_SECONDS)
\t\tpr_info("PortKit: initial uptime offset %d seconds\\n",
\t\t\tCONFIG_PORTKIT_BOOT_UPTIME_OFFSET_SECONDS);''')
clock.write_text(data)
(R/'kernel-patch.json').write_text(json.dumps({'base_commit':subprocess.check_output(['git','-C',str(SRC),'rev-parse','HEAD'],text=True).strip(),
    'base_working_diff_sha256':sha(subprocess.check_output(['git','-C',str(SRC),'diff'])),
    'timekeeping_before':sha(before.encode()),'timekeeping_after':sha(data.encode()),
    'initial_offset_seconds':2592000,'realtime_modified':False,'rate_modified':False},indent=2))
subprocess.run(['git','-C',str(NEW),'diff'],stdout=(R/'kernel-working-tree.patch').open('w'),check=True)
print(json.dumps({'workspace':str(R),'kernel_source':str(NEW),'profile':profile,'identity_files_changed':len(changes)},indent=2),flush=True)
