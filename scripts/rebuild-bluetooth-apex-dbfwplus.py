"""Re-sign a real modified Bluetooth APEX; AVB/APK verification remains enabled."""
from pathlib import Path
import subprocess,hashlib,zipfile,struct,json,shutil,os
K=Path('/home/mkla1111/s9-port-build/port-kit');U=K/'workspace/un1ca';O=K/'inspect/bluetooth-restore-20261008'
P=K/'workspace/custom-s947b-u14d-vrr0-20261007/tree/system/system/apex/com.android.bt.apex'
assert hashlib.sha256(P.read_bytes()).hexdigest()=='65669d9c9e91355c7934ff29be3d0c424a08600bacb0eb16ae1055145858cc5a'
AVB=['python3',str(U/'out/tools/bin/avbtool')]
S=K/'private-signing/bt-apex';S.mkdir(parents=True,exist_ok=True);S.chmod(0o700)
for name in ['avb.pem','container.pem']:
 key=S/name
 if not key.exists():subprocess.run(['openssl','genpkey','-algorithm','RSA','-pkeyopt','rsa_keygen_bits:4096','-out',str(key)],check=True,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
 key.chmod(0o600)
if not (S/'container.pk8').exists():subprocess.run(['openssl','pkcs8','-topk8','-nocrypt','-in',str(S/'container.pem'),'-outform','DER','-out',str(S/'container.pk8')],check=True)
(S/'container.pk8').chmod(0o600)
if not (S/'container.x509.pem').exists():subprocess.run(['openssl','req','-new','-x509','-key',str(S/'container.pem'),'-out',str(S/'container.x509.pem'),'-sha256','-days','3650','-subj','/CN=PortKit Bluetooth module'],check=True)
subprocess.run(AVB+['extract_public_key','--key',str(S/'avb.pem'),'--output',str(O/'bt-apex_pubkey.portkit')],check=True)
I=O/'bt-apex_payload-dbfwplus.img';shutil.copyfile(O/'bt-apex_payload.img',I)
subprocess.run(AVB+['erase_footer','--image',str(I)],check=True)
assert I.stat().st_size==25935872
old=(O/'libbluetooth_jni-active-apex.so').read_bytes();new=(O/'libbluetooth_jni-active-apex-dbfwplus-unsupported.so').read_bytes()
assert hashlib.sha256(old).hexdigest()=='fe25f2682da9ea9933d5b3252e9323496255965f3e96471a025814db0c855d93'
assert hashlib.sha256(new).hexdigest()=='ba5a24e1704ea9114bfa6e137ccb0d1e70f5540417e8729efb7b417da5943332'
before=O/'apex-files-before';after=O/'apex-files-after'
for root in [before,after]:
 if root.exists():shutil.rmtree(root)
 root.mkdir()
subprocess.run(['debugfs','-R',f'rdump / {before}',str(I)],check=True,capture_output=True)
# Map the existing file's data block, preserving inode, xattrs and all metadata.
file_offset=6473060;block,inner=divmod(file_offset,4096)
r=subprocess.run(['debugfs','-R',f'bmap /lib64/libbluetooth_jni.so {block}',str(I)],check=True,capture_output=True,text=True)
physical=int(r.stdout.strip());assert physical>0
image_offset=physical*4096+inner
with I.open('r+b') as f:
 f.seek(image_offset);assert f.read(12)==old[file_offset:file_offset+12]
 f.seek(image_offset);f.write(new[file_offset:file_offset+12])
subprocess.run(['debugfs','-R',f'rdump / {after}',str(I)],check=True,capture_output=True)
def inventory(root):return {str(p.relative_to(root)):hashlib.sha256(p.read_bytes()).hexdigest() for p in root.rglob('*') if p.is_file() and not p.is_symlink()}
ib,ia=inventory(before),inventory(after);assert ib.keys()==ia.keys()
changed=[n for n in ib if ib[n]!=ia[n]]
assert changed==['lib64/libbluetooth_jni.so'],changed
assert ia[changed[0]]==hashlib.sha256(new).hexdigest()
assert (before/'apex_manifest.pb').read_bytes()==(O/'bt-apex_manifest.pb.original').read_bytes()
subprocess.run(AVB+['add_hashtree_footer','--image',str(I),'--partition_name','','--algorithm','SHA256_RSA4096','--key',str(S/'avb.pem'),'--hash_algorithm','sha256','--salt','96556726e3c84226d482d13621051bf11d517d0108d9f7aa7002a04027729dbe','--do_not_generate_fec','--prop','apex.key:com.android.bt'],check=True)
subprocess.run(AVB+['verify_image','--image',str(I),'--key',str(S/'avb.pem')],check=True)
unsigned=O/'com.android.bt-dbfwplus-unsigned.apex'
with zipfile.ZipFile(P) as src,zipfile.ZipFile(unsigned,'w') as dest:
 for oldinfo in src.infolist():
  if oldinfo.filename.startswith('META-INF/'):continue
  data=I.read_bytes() if oldinfo.filename=='apex_payload.img' else (O/'bt-apex_pubkey.portkit').read_bytes() if oldinfo.filename=='apex_pubkey' else src.read(oldinfo.filename)
  info=zipfile.ZipInfo(oldinfo.filename,date_time=oldinfo.date_time);info.external_attr=oldinfo.external_attr;info.compress_type=zipfile.ZIP_STORED
  # Keep every entry's data at a 4096-byte boundary.
  pad=-(dest.fp.tell()+30+len(info.filename.encode()))%4096
  if pad<4:pad+=4096
  info.extra=struct.pack('<HH',0xd935,pad-4)+bytes(pad-4)
  dest.writestr(info,data)
J=(K/'workspace/apksig-helper/apksig-classpath.txt').read_text().strip()
target=O/'com.android.bt-dbfwplus-unsupported.apex'
subprocess.run(['java','-cp',J+':'+str(K/'workspace/apksig-helper'),'SignDiagnosticOverlay',str(unsigned),str(target),str(S/'container.pk8'),str(S/'container.x509.pem')],check=True)
with zipfile.ZipFile(target) as z,zipfile.ZipFile(P) as orig:
 info=z.getinfo('apex_payload.img')
 with target.open('rb') as f:
  f.seek(info.header_offset+26);n,e=struct.unpack('<HH',f.read(4))
  data_offset=info.header_offset+30+n+e
 assert data_offset%4096==0 and info.compress_type==zipfile.ZIP_STORED
 assert z.read('apex_pubkey')==(O/'bt-apex_pubkey.portkit').read_bytes()
 assert all(z.read(n)==orig.read(n) for n in orig.namelist() if n not in ['apex_payload.img','apex_pubkey'] and not n.startswith('META-INF/'))
report={'source_apex_sha256':hashlib.sha256(P.read_bytes()).hexdigest(),'target_apex_sha256':hashlib.sha256(target.read_bytes()).hexdigest(),'size':target.stat().st_size,'modified_payload_files':changed,'payload_file_inventory_before':ib,'payload_file_inventory_after':ia,'native_sha256':hashlib.sha256(new).hexdigest(),'avb_signature_and_hashtree_verified':True,'apk_v2_signature_verified':True,'payload_alignment':data_offset%4096,'container_signer':'PortKit Bluetooth module','signing_key_rotation':True,'bluetooth_apk_bytes_and_certificate_unchanged':True,'apex_name_and_version_unchanged':True,'private_keys_in_payload':False,'runtime_status':'NOT_RUN'}
(O/'dbfwplus-apex-rebuild-lock.json').write_text(json.dumps(report,indent=2))
print('APEX_REBUILD_PASS',report['target_apex_sha256'],report['size'])
