"""Sign one common OS payload with physical-model BOOT/identity selection."""
from pathlib import Path
import hashlib, importlib.util, json, os, re, shutil, subprocess, sys, zipfile
K=Path('/home/mkla1111/s9-port-build/port-kit');U=K/'workspace/un1ca';R=K/'workspace/universal-fn'
P=R/'payload';O=R/'out';O.mkdir(exist_ok=True)
manifest=json.loads((R/'build-manifest.json').read_text())
assert manifest['status']=='CLEAN_IMAGES_VERIFIED_NOT_FLASH_TESTED'
assert not manifest['userdata_included'] and not manifest['protected_state_included']

def sha(p):
    h=hashlib.sha256()
    with p.open('rb') as f:
        while b:=f.read(8*1024*1024):h.update(b)
    return h.hexdigest()

for part,entry in manifest['payloads'].items():
    assert sha(R/'images'/(part+'.img'))==entry['sha256']
    compressed=P/(part+'.new.dat.br')
    if '--reuse-payload' in sys.argv:
        assert sha(compressed)==entry['compressed_sha256']
    else:
        encoder=subprocess.Popen(['brotli','-f','-q','4','-w','22','-o',str(compressed)],stdin=subprocess.PIPE)
        with (R/'images'/(part+'.img')).open('rb') as f:shutil.copyfileobj(f,encoder.stdin,65536)
        encoder.stdin.close();assert encoder.wait()==0
    entry['compressed_sha256']=sha(compressed);entry['compressed_size']=compressed.stat().st_size
    blocks=entry['size']//4096
    (P/(part+'.transfer.list')).write_text(f'4\n{blocks}\n0\n0\nnew 2,0,{blocks}\n')
    (P/(part+'.patch.dat')).write_bytes(b'')
    print('PAYLOAD_READY',part,entry['compressed_size'],flush=True)

# Common images use real G965F identity. Only explicit property files are changed
# for N after writing; verified old/new hashes guard these in-place writes.
inventory=json.loads((R/'file-inventory.json').read_text());identity=[]
variant=R/'variant-n';variant.mkdir(exist_ok=True)
script=['#!/sbin/sh','set -eu','model="$(getprop ro.boot.em.model)"',
        'case "$model" in SM-G965F) echo G965F_IDENTITY_RETAINED; exit 0;; SM-G965N) ;; *) exit 1;; esac',
        'mount -t ext4 /dev/block/platform/11120000.ufs/by-name/SYSTEM /system_root',
        'mount -t ext4 /dev/block/platform/11120000.ufs/by-name/VENDOR /vendor',
        'mount -t ext4 /dev/block/platform/11120000.ufs/by-name/ODM /odm',
        "trap 'umount /odm; umount /vendor; umount /system_root' EXIT"]
for part,rows in inventory.items():
    for rel,row in rows.items():
        if not rel.endswith('build.prop'):continue
        old=(R/'tree'/part/rel).read_text()
        if part in ('vendor','odm'):
            new='\n'.join(line.replace('SM-G965F','SM-G965N').replace('star2ltexx','star2lteks') if line.startswith('ro.product.') else line for line in old.splitlines())+'\n'
        else:new=old.replace('SM-G965F','SM-G965N').replace('star2ltexx','star2lteks')
        if old==new:continue
        payload=f'{part}__'+rel.replace('/','__');(variant/payload).write_text(new)
        device=('/system_root' if part=='system' else '/'+part)+'/'+rel
        before=hashlib.sha256(old.encode()).hexdigest();after=hashlib.sha256(new.encode()).hexdigest()
        identity.append({'partition':part,'path':rel,'before':before,'after':after,'payload':payload})
        script.append(f'[ "$(sha256sum {device} | cut -d " " -f1)" = {before} ]')
for entry in identity:
    device=('/system_root' if entry['partition']=='system' else '/'+entry['partition'])+'/'+entry['path']
    script.extend([f'cat /tmp/portkit-universal/variant-n/{entry["payload"]} >{device}',
                   f'[ "$(sha256sum {device} | cut -d " " -f1)" = {entry["after"]} ]'])
script.extend(['sync','echo G965N_IDENTITY_VERIFIED'])
(variant/'install.sh').write_text('\n'.join(script)+'\n')
verify=['#!/sbin/sh','set -eu','B=/dev/block/platform/11120000.ufs/by-name']
for part,entry in manifest['payloads'].items():
    verify.append(f'[ "$(sha256sum "$B/{part.upper()}" | cut -d " " -f1)" = {entry["sha256"]} ]')
verify.append('case "$(getprop ro.boot.em.model)" in')
for model,entry in manifest['boots'].items():
    verify.append(f'{model}) [ "$(head -c {entry["size"]} "$B/BOOT" | sha256sum | cut -d " " -f1)" = {entry["sha256"]} ] ;;')
verify.extend(['*) exit 1 ;;','esac','echo PHYSICAL_OS_AND_BOOT_HASH_PASS'])
(R/'verify-raw.sh').write_text('\n'.join(verify)+'\n')
manifest['n_identity_patch']=identity
layout_helper=O/'bootstrap/sgdisk-static'
assert sha(layout_helper)=='559e4ebc2fea520f897cf0382bbedd1b7e64d58b819c20c1b52e4b1b43a17631'
manifest['layout_helper_sha256']=sha(layout_helper)
(R/'sgdisk.sha256').write_text(manifest['layout_helper_sha256']+'\n')
probe=K/'assets/installer/key-persistence-probe.jar'
manifest['owned_key_probe_sha256']=sha(probe)
manifest['brotli']={'version':'1.2.0','quality':4,'lgwin':22,'size_hint':0,'mode':'generic'}
manifest['installer']={'models':['SM-G965F','SM-G965N'],'hardware_revision':[26,255],
    'requires_prepared_layout':True,'fresh_format':['USERDATA','CACHE'],
    'never_write':['EFS','PARAM','UP_PARAM','KEYSTORAGE','DTB','DTBO','RECOVERY','RADIO','NAD_REFER','PERSISTENT','MISC','STEADY','DQMDBG','BOTA0','BOTA1','BOTA2'],
    'direct_old_twrp_zip_ui':'NOT SUPPORTED; ADB bootstrap required','aroma':False}
(R/'build-manifest.json').write_text(json.dumps(manifest,indent=2))
updater=K/'assets/installer/updater-star2lte-compatible'
assert sha(updater)=='5a2706c9825558f91f45b4db5dc0cd9a82971128cadfad7cceed6153eb5d1d45'
edify='''ui_print("PortKit universal G965F/N Android 16 - FRESH DATA");
assert(getprop("ro.boot.em.model") == "SM-G965F" || getprop("ro.boot.em.model") == "SM-G965N");
package_extract_dir("portkit", "/tmp/portkit-universal");
assert(run_program("/sbin/sh", "/tmp/portkit-universal/preflight.sh", "--install") == 0);
'''
for part,fraction in [('system',0.75),('vendor',0.15),('odm',0.08)]:
    edify+=f'''ui_print("Writing {part}...");
show_progress({fraction}, 0);
assert(block_image_update("/dev/block/platform/11120000.ufs/by-name/{part.upper()}", package_extract_file("{part}.transfer.list"), "{part}.new.dat.br", "{part}.patch.dat"));
'''
edify+='''ifelse(getprop("ro.boot.em.model") == "SM-G965F",
    assert(package_extract_file("boot-SM-G965F.img", "/dev/block/platform/11120000.ufs/by-name/BOOT")),
    assert(package_extract_file("boot-SM-G965N.img", "/dev/block/platform/11120000.ufs/by-name/BOOT")));
assert(run_program("/sbin/sh", "/tmp/portkit-universal/verify-raw.sh") == 0);
assert(run_program("/sbin/sh", "/tmp/portkit-universal/variant-n/install.sh") == 0);
assert(run_program("/sbin/sync") == 0);
set_progress(1.0);
ui_print("Universal OS + actual device identity installed. Bootstrap removes fresh staging before boot.");
'''
unsigned=O/'PortKit_Universal_G965FN_Android16-unsigned.zip'
signed=O/'PortKit_Universal_G965FN_Android16-sign.zip'
with zipfile.ZipFile(unsigned,'w',compression=zipfile.ZIP_STORED,allowZip64=True) as z:
    z.write(updater,'META-INF/com/google/android/update-binary')
    z.writestr('META-INF/com/google/android/updater-script',edify)
    for src,dest in [('universal-preflight.sh','preflight.sh'),('universal-stage-check.sh','stage-check.sh'),('universal-stage-fresh.sh','stage-fresh.sh')]:
        script=re.sub(r'/data/media/0/PortKit_[A-Za-z0-9_-]+\.zip','/data/media/0/'+signed.name,(K/'scripts'/src).read_text())
        z.writestr('portkit/'+dest,script)
    z.write(K/'scripts/universal-prepare-layout.sh','portkit/prepare-layout.sh')
    z.write(R/'sgdisk.sha256','portkit/sgdisk.sha256')
    z.write(probe,'portkit/key-persistence-probe.jar')
    z.write(R/'build-manifest.json','portkit/build-manifest.json')
    z.write(R/'verify-raw.sh','portkit/verify-raw.sh')
    for path in sorted(variant.iterdir()):z.write(path,'portkit/variant-n/'+path.name)
    for path in sorted(P.iterdir()):z.write(path,path.name)
subprocess.run([str(U/'out/tools/bin/signapk'),'-w',str(K/'private/ota/portkit_ota.x509.pem'),str(K/'private/ota/portkit_ota.pk8'),str(unsigned),str(signed)],check=True)
spec=importlib.util.spec_from_file_location('portkit',K/'tools/portkit.py');module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module)
with zipfile.ZipFile(signed) as z:
    assert z.testzip() is None and len(z.namelist())==len(set(z.namelist()))
    module.verify_zip_signature(signed,z.namelist(),z)
    assert z.read('META-INF/com/google/android/updater-script').decode()==edify
    stage_check=z.read('portkit/stage-check.sh').decode()
    assert '/data/media/0/'+signed.name in stage_check
    assert not any(any(x in name.lower() for x in ('userdata.img','efs.img','persist.img','frp.img','keybox','aroma')) for name in z.namelist())
receipt={'zip':signed.name,'size':signed.stat().st_size,'sha256':sha(signed),
         'whole_file_signature':'PASS','zip_crc':'PASS','raw_snapshot_blocks_in_release':False,
         'fresh_f_test':'PENDING','fresh_n_test':'PENDING','large_zip_transport':'ADB native updater bootstrap',
         'clean_full_un1ca_source_rebuild':False}
(O/'release.json').write_text(json.dumps(receipt,indent=2))
(O/(signed.name+'.sha256')).write_text(receipt['sha256']+'  '+signed.name+'\n')
shutil.copyfile(R/'build-manifest.json',O/'build-manifest.json')
deployment=(K/'scripts/deploy-universal.py').read_text()
assert deployment.count('EXPECTED_RELEASE_SHA256 = None')==1
(O/'Deploy-Universal.py').write_text(deployment.replace('EXPECTED_RELEASE_SHA256 = None',
    'EXPECTED_RELEASE_SHA256 = '+repr(receipt['sha256'])))
print('UNIVERSAL_SIGNED_ZIP_READY',json.dumps(receipt),flush=True)
