"""Deploy the signed universal ROM through a recovery ADB bootstrap.

Default mode only inventories selected devices. --flash --fresh explicitly
requests destructive fresh installation. Every operation targets a serial.
"""
import argparse, concurrent.futures, datetime, hashlib, json, os, pathlib, re
import subprocess, sys, time, zipfile

EXPECTED_RELEASE_SHA256 = None  # Replaced in the generated release tool.
ZIP_NAME='PortKit_Universal_G965FN_Android16-sign.zip'
REMOTE='/tmp/portkit-universal'
REMOTE_ZIP='/data/media/0/'+ZIP_NAME
MODELS={'SM-G965F','SM-G965N'}
KEYS=['ro.boot.em.model','ro.bootloader','ro.boot.revision','ro.product.model',
      'ro.build.fingerprint','sys.boot_completed']

def digest(path):
    h=hashlib.sha256()
    with path.open('rb') as f:
        while block:=f.read(8*1024*1024):h.update(block)
    return h.hexdigest()

def safe_serial(serial):
    if not re.fullmatch(r'[A-Za-z0-9._-]{1,80}',serial):raise ValueError('Invalid serial')
    return serial

def validate_identity(values):
    model=values['ro.boot.em.model'];loader=values['ro.bootloader']
    if model not in MODELS or not loader.startswith(model.removeprefix('SM-')):
        raise ValueError('Unsupported physical model/bootloader')
    rev=values['ro.boot.revision']
    if not rev.isdigit() or not 26<=int(rev)<=255:raise ValueError('Unsupported hardware revision')
    return model

def inspect_package(path, expected, stage):
    if not expected or not re.fullmatch(r'[a-f0-9]{64}',expected):
        raise ValueError('A trusted release SHA256 pin is required')
    if digest(path)!=expected:raise ValueError('Release SHA256 mismatch')
    stage.mkdir(parents=True,exist_ok=True)
    with zipfile.ZipFile(path) as z:
        names=z.namelist()
        if len(names)!=len(set(names)):raise ValueError('Duplicate ZIP entries')
        for name in names:
            p=pathlib.PurePosixPath(name)
            if p.is_absolute() or '..' in p.parts or '\\' in name:raise ValueError('Unsafe ZIP path')
            allowed=(name.startswith('META-INF/') or name.startswith('portkit/')
                     or name in {'boot-SM-G965F.img','boot-SM-G965N.img'}
                     or re.fullmatch(r'(system|vendor|odm)\.(new\.dat\.br|transfer\.list|patch\.dat)',name))
            if not allowed:raise ValueError('Unexpected release payload: '+name)
            if re.search(r'(^|/)(efs|userdata|persist|persistent|frp|keybox|rpmb)(\.|/|$)',name,re.I):
                raise ValueError('Protected-state payload prohibited')
        manifest=json.loads(z.read('portkit/build-manifest.json'))
        if manifest['userdata_included'] or manifest['protected_state_included']:
            raise ValueError('Private-state inclusion prohibited')
        if set(manifest['payloads'])!={'system','vendor','odm'} or set(manifest['boots'])!=MODELS:
            raise ValueError('Wrong universal payload contract')
        profile=manifest.get('profile')
        allowed_profiles={'custom-s947b-u7d':604800,'custom-s947b-u14d':1209600}
        if profile and (profile.get('id') not in allowed_profiles
                        or profile.get('public_model')!='SM-S947B'
                        or profile.get('public_device')!='m2s'
                        or profile.get('public_product')!='m2sxxx'
                        or profile.get('uptime_offset_seconds')!=allowed_profiles.get(profile.get('id'))):
            raise ValueError('Unsupported custom identity/time profile')
        if 'portkit/stage-check.sh' not in names or ('/data/media/0/'+ZIP_NAME) not in z.read('portkit/stage-check.sh').decode('utf-8'):
            raise ValueError('Fresh staging ZIP path does not match this release tool')
        for name in names:
            if name.startswith('portkit/') and not name.endswith('/'):
                output=stage/pathlib.PurePosixPath(name).relative_to('portkit')
                output.parent.mkdir(parents=True,exist_ok=True);output.write_bytes(z.read(name))
        (stage/'native-updater').write_bytes(z.read('META-INF/com/google/android/update-binary'))
    if digest(stage/'native-updater')!='5a2706c9825558f91f45b4db5dc0cd9a82971128cadfad7cceed6153eb5d1d45':
        raise ValueError('Recovery updater drift')
    return manifest

class Device:
    def __init__(self,adb,serial,out):
        self.adb=adb;self.serial=safe_serial(serial);self.out=out/serial
        self.identity_profile=None
        self.out.mkdir(parents=True,exist_ok=True)
    def run(self,*args,timeout=40,check=True):
        # Fresh userdata has no /data/local/tmp. Legacy mksh heredocs require
        # an existing TMPDIR; keep recovery script temporaries in its RAM disk.
        if len(args)>1 and args[:2]==('shell','/sbin/sh'):
            args=('shell','env','TMPDIR=/tmp',*args[1:])
        stamp=datetime.datetime.now(datetime.timezone.utc).isoformat()
        with (self.out/'commands.log').open('a',encoding='utf-8') as log:
            log.write(stamp+' '+json.dumps(args)+'\n')
            try:
                result=subprocess.run([self.adb,'-s',self.serial,*args],capture_output=True,
                                      text=True,encoding='utf-8',errors='replace',timeout=timeout,
                                      creationflags=subprocess.CREATE_NO_WINDOW if os.name=='nt' else 0)
            except subprocess.TimeoutExpired:
                log.write('TIMEOUT; no automatic destructive retry\n');raise
            log.write(result.stdout+result.stderr+'\n')
        if check and result.returncode:raise RuntimeError('ADB command failed: '+' '.join(args))
        return result.stdout.strip()
    def props(self):return {key:self.run('shell','getprop',key) for key in KEYS}
    def wait_state(self,target,seconds):
        deadline=time.monotonic()+seconds
        while time.monotonic()<deadline:
            try:
                if self.run('get-state',timeout=10,check=False)==target:return
            except subprocess.TimeoutExpired:pass
            time.sleep(3)
        raise RuntimeError('Timed out waiting for '+target+'; reconnect this device, not all ADB servers')
    def wait_boot(self,seconds):
        # adbd may briefly advertise "device" before shell commands work.
        # Only repeat read-only probes; never repeat format or flash here.
        deadline=time.monotonic()+seconds
        while time.monotonic()<deadline:
            try:
                if self.run('get-state',timeout=10,check=False)=='device':
                    if self.run('shell','getprop','sys.boot_completed',timeout=15,check=False)=='1':return
            except subprocess.TimeoutExpired:pass
            time.sleep(3)
        raise RuntimeError('Timed out waiting for Android boot completion and responsive ADB')
    def capture(self,name):
        values=self.props()
        values['selinux']=self.run('shell','getenforce')
        for key,table,setting in [('setup_complete','secure','user_setup_complete'),
                                  ('provisioned','global','device_provisioned'),
                                  ('auto_blocker','system','rampart_suw_main_on'),
                                  ('adb_enabled','global','adb_enabled')]:
            values[key]=self.run('shell','settings','get',table,setting)
        values['pids']=self.run('shell','pidof','system_server','surfaceflinger','keystore2')
        values['crash_log']=self.run('shell','logcat','-d','-b','crash','-v','threadtime',timeout=60)
        values['startup_linker_failures']=re.findall(r'^.*CANNOT LINK EXECUTABLE.*$',values['crash_log'],re.M)
        if values['startup_linker_failures']:
            values['mediametrics_pid']=self.run('shell','pidof','media.metrics',check=False)
            values['mediametrics_state']=self.run('shell','getprop','init.svc.mediametrics')
        (self.out/(name+'.json')).write_text(json.dumps(values,indent=2),encoding='utf-8')
        if values['sys.boot_completed']!='1' or values['selinux']!='Enforcing':
            raise RuntimeError('Boot/SELinux acceptance failed')
        expected_model=self.identity_profile['public_model'] if self.identity_profile else values['ro.boot.em.model']
        if values['ro.product.model']!=expected_model:
            raise RuntimeError('Public/physical model mismatch')
        if self.identity_profile:
            values['public_device']=self.run('shell','getprop','ro.product.device')
            values['public_product']=self.run('shell','getprop','ro.product.name')
            values['reported_uptime']=self.run('shell','cat','/proc/uptime')
            if (values['public_device']!=self.identity_profile['public_device']
                    or values['public_product']!=self.identity_profile['public_product']
                    or float(values['reported_uptime'].split()[0])<self.identity_profile['uptime_offset_seconds']):
                raise RuntimeError('Custom public identity/initial uptime acceptance failed')
            (self.out/(name+'.json')).write_text(json.dumps(values,indent=2),encoding='utf-8')
        if values['auto_blocker']!='0' or values['adb_enabled']!='1':
            raise RuntimeError('Auto Blocker/USB debugging persistence failed')
        if re.search(r'FATAL EXCEPTION|Fatal signal \d+',values['crash_log']):
            raise RuntimeError('Crash detected; inspect per-device report')
        if values['startup_linker_failures']:
            if (any('"/system/bin/mediametrics"' not in line for line in values['startup_linker_failures'])
                    or not values['mediametrics_pid'] or values['mediametrics_state']!='running'):
                raise RuntimeError('Unrecovered native linker failure; inspect per-device report')
            values['startup_warning']='Mediametrics early linker failure; service now running. Review restart stability separately.'
            (self.out/(name+'.json')).write_text(json.dumps(values,indent=2),encoding='utf-8')
        return values

def parse_lines(text):
    return dict(line.split('=',1) for line in text.splitlines() if '=' in line)

def deploy_one(args,serial,stage,manifest):
    device=Device(args.adb,serial,args.logs);result={'serial':serial,'mode':'flash' if args.flash else ('verify-reboot' if args.verify_reboot else ('check-boot' if args.check_boot else 'inventory'))}
    device.identity_profile=manifest.get('profile')
    try:
        state=device.run('get-state');values=device.props();model=validate_identity(values)
        result.update(state=state,properties=values,physical_model=model)
        if args.check_boot:
            device.wait_boot(args.boot_timeout)
            captured=device.capture('first-boot')
            result['first_boot']='PASS'
            result['status']='SETUP_REQUIRED' if captured['setup_complete']!='1' or captured['provisioned']!='1' else 'BOOT_CHECK_PASS'
            return result
        if args.verify_reboot:
            if state!='device':raise RuntimeError('Reboot verification requires Android')
            before=device.capture('before-reboot')
            if before['setup_complete']!='1' or before['provisioned']!='1':
                result['status']='SETUP_REQUIRED';return result
            probe=stage/'key-persistence-probe.jar'
            if digest(probe)!=manifest['owned_key_probe_sha256']:raise RuntimeError('Owned-key probe hash mismatch')
            device.run('push',str(probe),'/data/local/tmp/key-persistence-probe.jar')
            def keys(mode):
                return device.run('shell','env','CLASSPATH=/data/local/tmp/key-persistence-probe.jar',
                                  'timeout','30','app_process','/system/bin','PortkitKeyPersistenceProbe',mode,timeout=45)
            keys('prepare');keys('verify')
            boot_id=device.run('shell','cat','/proc/sys/kernel/random/boot_id')
            device.run('reboot');device.wait_boot(args.boot_timeout)
            after=device.capture('after-reboot')
            if device.run('shell','cat','/proc/sys/kernel/random/boot_id')==boot_id:raise RuntimeError('Boot ID did not change')
            if after['setup_complete']!='1' or after['provisioned']!='1':raise RuntimeError('Setup state did not persist')
            evidence=keys('verify')
            (device.out/'key-after-reboot.txt').write_text(evidence+'\n')
            keys('cleanup')
            result['status']='BOOT_SETTINGS_OWNED_TEE_KEY_REBOOT_PASS'
            result['limits']='Measured reboot only; no Google certification or sustained-load qualification'
            return result
        if not args.flash:
            result['status']='INVENTORY_PASS_RECOVERY_REQUIRED_FOR_GEOMETRY' if state!='recovery' else 'RECOVERY_INVENTORY_PASS'
            if state=='recovery':
                device.run('shell','mkdir','-p',REMOTE)
                device.run('push',str(stage/'preflight.sh'),REMOTE+'/preflight.sh')
                result['geometry']=parse_lines(device.run('shell','/sbin/sh',REMOTE+'/preflight.sh'))
            return result
        if state!='recovery':
            device.run('reboot','recovery');device.wait_state('recovery',180)
        # Recheck physical identity from recovery before any destructive operation.
        if validate_identity(device.props())!=model:raise RuntimeError('Identity changed across recovery')
        device.run('shell','mkdir','-p',REMOTE)
        device.run('push',str(stage)+os.sep+'.',REMOTE,timeout=180)
        audit=device.run('shell','/sbin/sh',REMOTE+'/preflight.sh')
        geometry=parse_lines(audit);result['geometry']=geometry
        if geometry.get('LAYOUT_READY')!='1':
            if not args.prepare_layout:raise RuntimeError('Layout not ready; --prepare-layout requires tested helper')
            helper=args.layout_helper or pathlib.Path(__file__).parent/'bootstrap'/'sgdisk-static'
            helper_hash=manifest.get('layout_helper_sha256')
            if not helper_hash or not helper.is_file() or digest(helper)!=helper_hash:
                raise RuntimeError('Missing/hash-mismatched validated layout helper')
            device.run('push',str(helper),REMOTE+'/sgdisk-static')
            device.run('shell','chmod','755',REMOTE+'/sgdisk-static')
            device.run('shell','/sbin/sh',REMOTE+'/prepare-layout.sh','--pretend',timeout=120)
            device.run('pull',REMOTE+'/gpt-planned.txt',str(device.out/'gpt-planned.txt'))
            device.run('shell','/sbin/sh',REMOTE+'/prepare-layout.sh','--apply',timeout=180)
            for name in ('gpt-apply.log','gpt-verify.txt','protected-before.txt','protected-after.txt'):
                device.run('pull',REMOTE+'/'+name,str(device.out/name))
            device.run('reboot','recovery');device.wait_state('recovery',180)
            device.run('shell','mkdir','-p',REMOTE)
            device.run('push',str(stage)+os.sep+'.',REMOTE,timeout=180)
            geometry=parse_lines(device.run('shell','/sbin/sh',REMOTE+'/preflight.sh'))
            if geometry.get('LAYOUT_READY')!='1':raise RuntimeError('Post-repartition geometry does not match')
            result['geometry_after_layout']=geometry
        # All package, identity and geometry checks precede the fresh format.
        result['phase']='fresh_format'
        if args.use_prepared_data:
            device.run('shell','/sbin/sh',REMOTE+'/stage-check.sh')
            result['fresh_stage']='REUSED_VERIFIED_EMPTY_FILESYSTEM'
        else:
            device.run('shell','/sbin/sh',REMOTE+'/stage-fresh.sh',timeout=300)
        result['phase']='upload'
        if not args.use_prepared_data:
            device.run('push',str(args.zip),REMOTE_ZIP,timeout=3600)
        remote_hash=device.run('shell','sha256sum',REMOTE_ZIP,timeout=600).split()[0]
        if remote_hash!=args.expected_sha256:raise RuntimeError('On-device ZIP hash mismatch')
        runner=stage/'run-native.sh'
        device.run('push',str(runner),REMOTE+'/run-native.sh')
        result['phase']='native_updater'
        device.run('shell','/sbin/sh',REMOTE+'/run-native.sh',timeout=3600)
        device.run('pull',REMOTE+'/native-install.log',str(device.out/'native-install.log'))
        if device.run('shell','cat',REMOTE+'/native-install.exit')!='0':raise RuntimeError('Native updater failed')
        device.run('shell','rm','-f',REMOTE_ZIP,'/data/.portkit-universal-fresh')
        device.run('shell','sync');result['install']='PASS'
        if args.no_reboot:
            result['status']='INSTALLED_BOOT_TEST_PENDING';return result
        device.run('reboot');device.wait_boot(args.boot_timeout)
        first=device.capture('first-boot');result['first_boot']='PASS'
        if first['setup_complete']!='1' or first['provisioned']!='1':
            result['status']='SETUP_REQUIRED';return result
        device.run('reboot');device.wait_boot(args.boot_timeout)
        reboot=device.capture('after-reboot')
        if reboot['setup_complete']!='1' or reboot['provisioned']!='1':raise RuntimeError('Setup state did not persist')
        result['status']='BOOT_AND_SETTINGS_REBOOT_PASS'
        result['limits']='Does not certify Play Integrity, idle/load stability or app/user-key persistence'
    except Exception as error:
        result.update(status='FAILED',error=str(error))
        # Read-only log retrieval only. Never retry a wipe, repartition or flash.
        try:device.run('pull',REMOTE+'/native-install.log',str(device.out/'failure-native-install.log'),timeout=15,check=False)
        except Exception:pass
    finally:
        (device.out/'result.json').write_text(json.dumps(result,indent=2),encoding='utf-8')
    return result

def main(argv=None):
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--adb',default='adb')
    parser.add_argument('--zip',type=pathlib.Path,default=pathlib.Path(__file__).parent/ZIP_NAME)
    parser.add_argument('--expected-sha256',default=EXPECTED_RELEASE_SHA256)
    parser.add_argument('--serial',action='append',default=[])
    parser.add_argument('--all',action='store_true',help='Explicitly select all connected Android/recovery devices')
    parser.add_argument('--flash',action='store_true')
    parser.add_argument('--verify-reboot',action='store_true',help='After manual setup, verify settings and owned TEE keys across reboot; no wipe')
    parser.add_argument('--check-boot',action='store_true',help='Resume read-only first-boot verification after an ADB reconnect; never flash or reboot')
    parser.add_argument('--fresh',action='store_true',help='Authorize erasing USERDATA and CACHE on selected devices')
    parser.add_argument('--use-prepared-data',action='store_true',help='Resume only the validated empty fresh staging filesystem and already uploaded pinned ZIP; no format or upload')
    parser.add_argument('--prepare-layout',action='store_true')
    parser.add_argument('--layout-helper',type=pathlib.Path)
    parser.add_argument('--no-reboot',action='store_true')
    parser.add_argument('--boot-timeout',type=int,default=600)
    parser.add_argument('--jobs',type=int,default=1)
    parser.add_argument('--logs',type=pathlib.Path,default=pathlib.Path(__file__).parent/'device-logs')
    parser.add_argument('--check-package',action='store_true')
    args=parser.parse_args(argv)
    if args.flash and not args.fresh:parser.error('--flash requires explicit --fresh; USERDATA and CACHE will be erased')
    if args.flash and args.verify_reboot:parser.error('--flash and --verify-reboot are separate operations')
    if args.check_boot and (args.flash or args.verify_reboot):parser.error('--check-boot is separate from flash/reboot verification')
    if args.use_prepared_data and not (args.flash and args.fresh):parser.error('--use-prepared-data requires --flash --fresh and validated empty staging')
    if args.prepare_layout and not args.flash:parser.error('--prepare-layout requires --flash --fresh')
    if not 1<=args.jobs<=8:parser.error('--jobs must be 1..8')
    if args.all and args.serial:parser.error('Use --all or explicit --serial, not both')
    args.zip=args.zip.resolve();args.logs=args.logs.resolve();args.logs.mkdir(parents=True,exist_ok=True)
    # One package validation per batch; immutable bootstrap shared among workers.
    stage=args.logs/'bootstrap';manifest=inspect_package(args.zip,args.expected_sha256,stage)
    runner='''#!/sbin/sh
set -u
export TMPDIR=/tmp
chmod 755 /tmp/portkit-universal/native-updater
/tmp/portkit-universal/native-updater 3 1 /data/media/0/PortKit_Universal_G965FN_Android16-sign.zip >/tmp/portkit-universal/native-install.log 2>&1
rc=$?
echo "$rc" >/tmp/portkit-universal/native-install.exit
tail -40 /tmp/portkit-universal/native-install.log
exit "$rc"
'''
    (stage/'run-native.sh').write_text(runner,encoding='utf-8',newline='\n')
    if args.check_package:print('PACKAGE_HASH_CONTRACT_PASS');return 0
    serials=args.serial
    if args.all:
        listed=subprocess.run([args.adb,'devices'],capture_output=True,text=True,check=True).stdout
        serials=[line.split()[0] for line in listed.splitlines() if len(line.split())==2 and line.split()[1] in ('device','recovery')]
    if not serials:parser.error('Select at least one --serial or explicitly --all')
    if len(serials)!=len(set(serials)):parser.error('Duplicate serial selection')
    for serial in serials:safe_serial(serial)
    with concurrent.futures.ThreadPoolExecutor(max_workers=args.jobs) as pool:
        results=list(pool.map(lambda serial:deploy_one(args,serial,stage,manifest),serials))
    (args.logs/'batch-result.json').write_text(json.dumps(results,indent=2),encoding='utf-8')
    print(json.dumps(results,indent=2))
    return 1 if any(row['status']=='FAILED' for row in results) else 0

if __name__=='__main__':sys.exit(main())
