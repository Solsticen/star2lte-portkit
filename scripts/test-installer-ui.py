"""Installer gates: never invoke a destructive command on attached devices."""
from pathlib import Path
import importlib.util
import os
import sys
import tempfile
import zipfile
import unittest
import hashlib
from unittest import mock

here=Path(__file__).parent
sys.path.insert(0,str(here))
spec=importlib.util.spec_from_file_location('portkit_deploy',here/'deploy-universal.py')
engine=importlib.util.module_from_spec(spec);sys.modules['portkit_deploy']=engine;spec.loader.exec_module(engine)
import portkit_installer_core as core
import portkit_installer as ui

F=core.Phone('testF','device','SM-G965F','G965FXXUHFVG6','26')
N=core.Phone('testN','recovery','SM-G965N','G965NKSU5FVG2','26')


class InstallerGates(unittest.TestCase):
    def test_external_zip_detects_hardware_gate_and_wipe_repartition(self):
        with tempfile.TemporaryDirectory() as directory:
            root=Path(directory);rom=root/'external.zip';stage=root/'stage'
            script='''getprop("ro.boot.em.model") == "SM-G965F" || abort("wrong device");\nrun_program("/sbin/sh", "repartition.sh");\nblock_image_update("SYSTEM");\nformat("ext4", "EMMC", "/dev/block/USERDATA");'''
            with zipfile.ZipFile(rom,'w',zipfile.ZIP_DEFLATED) as archive:
                archive.writestr('META-INF/com/google/android/updater-script',script)
                archive.writestr('META-INF/com/google/android/update-binary',b'updater-binary')
                archive.writestr('system.new.dat.br',os.urandom(1200))
            manifest=core.inspect_external_package(rom,stage)
            self.assertEqual(manifest['target_models'],['SM-G965F'])
            self.assertTrue(manifest['dangerous']['repartition'])
            self.assertTrue(manifest['dangerous']['format_userdata'])
            self.assertTrue(manifest['dangerous']['write_os_boot'])
            self.assertTrue(manifest['update_binary'].is_file())

    def test_external_zip_rejects_g965n_and_protected_state(self):
        with tempfile.TemporaryDirectory() as directory:
            root=Path(directory)
            for model,extra,expected in [
                ('SM-G965N','', 'model'),
                ('SM-G965F','package_extract_file("efs.img", "EFS");', 'protected'),
            ]:
                rom=root/(model+'.zip')
                script=f'getprop("ro.boot.em.model") == "{model}" || abort("wrong device"); {extra}'
                with zipfile.ZipFile(rom,'w',zipfile.ZIP_DEFLATED) as archive:
                    archive.writestr('META-INF/com/google/android/updater-script',script)
                    archive.writestr('META-INF/com/google/android/update-binary',b'updater-binary')
                with self.assertRaises(ValueError):core.inspect_external_package(rom,root/'stage')

    def test_external_chunking_reconstructs_exactly_eight_parts(self):
        with tempfile.TemporaryDirectory() as directory:
            root=Path(directory);source=root/'source.zip';source.write_bytes(bytes(range(80)))
            base,remainder=divmod(source.stat().st_size,core.EXTERNAL_CHUNK_COUNT)
            result=bytearray();offset=0
            for index in range(core.EXTERNAL_CHUNK_COUNT):
                size=base+(1 if index<remainder else 0);chunk=root/f'part-{index}.bin'
                chunk_hash=core._write_chunk(source,offset,size,chunk)
                data=chunk.read_bytes();self.assertTrue(data)
                self.assertEqual(chunk_hash,hashlib.sha256(data).hexdigest())
                result.extend(data);offset+=size
            self.assertEqual(len(result),source.stat().st_size)
            self.assertEqual(bytes(result),source.read_bytes())

    def test_external_identity_wait_retries_transient_recovery_properties(self):
        class Device:
            def __init__(self): self.calls=0
            def props(self):
                self.calls+=1
                if self.calls==1: raise RuntimeError('revision unavailable')
                return {'ro.boot.em.model':'SM-G965F','ro.bootloader':'G965FXXUHFVG6','ro.boot.revision':'26'}
        d=Device()
        with mock.patch.object(core.time,'sleep'):
            model,values=core._wait_external_identity(d,'testF',lambda *a:None,attempts=2,interval=0)
        self.assertEqual(model,'SM-G965F')
        self.assertEqual(values['ro.boot.revision'],'26')
        self.assertEqual(d.calls,2)

    def test_external_hash_read_retries_transient_adb_disconnect(self):
        expected='a'*64
        class Device:
            def __init__(self): self.calls=0
            def run(self,*args,**kwargs):
                self.calls+=1
                if args[0]=='get-state':
                    if self.calls<3: raise RuntimeError('device not found')
                    return 'recovery'
                if args[0]=='shell' and args[1]=='ls': return '-rw-r--r-- /data/media/0/part.bin'
                if args[0]=='shell' and args[1]=='sha256sum': return expected+'  /data/media/0/part.bin'
                raise AssertionError(args)
        d=Device()
        with mock.patch.object(core.time,'sleep'):
            digest=core._read_remote_sha256(d,'testF','/data/media/0/part.bin',lambda *a:None,
                                             reconnect_seconds=30,command_timeout=5)
        self.assertEqual(digest,expected)
        self.assertEqual(d.calls,5)

    def test_external_hash_read_reports_missing_file_only_while_recovery_is_connected(self):
        class Device:
            def run(self,*args,**kwargs):
                if args[0]=='get-state': return 'recovery'
                if args[0]=='shell' and args[1]=='ls': return ''
                raise AssertionError(args)
        self.assertIsNone(core._read_remote_sha256(Device(),'testF','/data/media/0/missing',
                                                   lambda *a:None,reconnect_seconds=2,command_timeout=1))

    def test_external_segment_resends_only_after_remote_file_is_confirmed_missing(self):
        expected='b'*64
        class Device:
            def __init__(self): self.pushes=0
            def run(self,*args,**kwargs):
                if args[0]=='push':
                    self.pushes+=1
                    if self.pushes==1: raise RuntimeError('failed to read copy response')
        d=Device(); local=Path('segment.tmp')
        with mock.patch.object(core,'_read_remote_sha256',side_effect=[None,expected]),mock.patch.object(core.time,'sleep'):
            core._push_verified_segment(d,'testF',local,'/data/media/0/segment.bin',expected,lambda *a:None)
        self.assertEqual(d.pushes,2)

    def test_external_storage_selector_uses_only_mounted_removable_filesystems(self):
        class Device:
            def run(self,*args,**kwargs):
                return ('/dev/block/sda25 /data ext4 rw,seclabel 0 0\n'
                        '/dev/block/mmcblk1p1 /external_sd exfat rw 0 0\n'
                        'tmpfs /tmp tmpfs rw 0 0\n')
        mounts=core._external_storage_mounts(Device())
        self.assertEqual(mounts,[(0,'/external_sd','exfat','/dev/block/mmcblk1p1')])

    def test_external_storage_selector_exposes_fat32_for_size_gate(self):
        class Device:
            def run(self,*args,**kwargs):
                return '/dev/block/mmcblk1p1 /external_sd vfat rw 0 0\n'
        mounts=core._external_storage_mounts(Device())
        self.assertEqual(mounts,[(0,'/external_sd','vfat','/dev/block/mmcblk1p1')])

    def test_remote_size_reads_ls_metadata_without_wc(self):
        class Device:
            def run(self,*args,**kwargs):
                self.assertion=args
                return '-rw-rw-rw-    1 0 1023 3252637050 Nov 2 12:11 /external_sd/PortKit-External/external-rom.zip\n'
        self.assertEqual(core._remote_file_size(Device(),'/external_sd/PortKit-External/external-rom.zip'),3252637050)

    def test_unica_final_format_retry_requires_exact_rom_and_terminal_markers(self):
        log=('E9810: could not unmount data aliases\n'
             'script aborted: E9810: Failed to format cache/omr/preload/data.\n')
        self.assertTrue(core._can_retry_unica_final_format(core.UN1CA_G965F_SHA256,'1',log))
        self.assertFalse(core._can_retry_unica_final_format('0'*64,'1',log))
        self.assertFalse(core._can_retry_unica_final_format(core.UN1CA_G965F_SHA256,'0',log))
        self.assertFalse(core._can_retry_unica_final_format(core.UN1CA_G965F_SHA256,'1',log.splitlines()[0]))

    def test_unica_postinstall_retry_is_not_generalized_to_other_roms(self):
        log=('E9810: could not unmount data aliases\n'
             'script aborted: E9810: Failed to format cache/omr/preload/data.\n')
        self.assertFalse(core._can_retry_unica_final_format('f'*64,'1',log))

    def test_custom_runner_uses_verified_engine_zip_path(self):
        with tempfile.TemporaryDirectory() as directory:
            p=Path(directory);rom=p/'custom.zip';rom.write_bytes(b'test')
            stage=p/'bootstrap';stage.mkdir()
            remote='/data/media/0/PortKit_Custom_S947B_G965FN_U14D_Android16-sign.zip'
            with mock.patch.object(engine,'inspect_package',return_value={}),mock.patch.object(engine,'REMOTE_ZIP',remote):
                core.prepare_package(rom,p,lambda *a:None)
            runner=(stage/'run-native.sh').read_text(encoding='utf-8')
            self.assertIn(remote,runner)
            self.assertNotIn('/data/media/0/PortKit_Universal_G965FN_Android16-sign.zip',runner)

    def test_no_confirmation_means_no_package_or_adb(self):
        with mock.patch.object(core,'prepare_package') as package,mock.patch.object(core,'scan') as scan:
            with self.assertRaises(ValueError):
                core.operate('rom.zip','adb',['testF'],'flash',False,Path('.'),lambda *a:None)
        package.assert_not_called();scan.assert_not_called()

    def test_unknown_zip_rejected_before_device_scan(self):
        with tempfile.TemporaryDirectory() as directory:
            p=Path(directory);rom=p/'cleaner.zip';rom.write_bytes(b'not the pinned ROM')
            with mock.patch.object(core,'scan') as scan:
                with self.assertRaises(ValueError):
                    core.operate(rom,'adb',['testF'],'flash',False,p,lambda *a:None,confirmed=True)
            scan.assert_not_called()

    def test_selection_requires_exact_supported_live_identity(self):
        bad=core.Phone('testF','device','SM-G965F','G965NKSU5FVG2','26')
        for phones,selected in [([F],[]),([F],['testF','testF']),([F],['newPhone']),([bad],['testF']),([core.Phone('testF','offline')],['testF'])]:
            with self.assertRaises(ValueError):core.validate_selection(phones,selected)
        self.assertEqual(core.validate_selection([F,N],['testN']),('testN',))
        with self.assertRaises(ValueError):core.validate_selection([F,N],['testN'],allowed_models={'SM-G965F'})

    def test_rescan_blocks_phone_swapped_after_ui_selection(self):
        with tempfile.TemporaryDirectory() as directory:
            p=Path(directory)
            with mock.patch.object(core,'prepare_package',return_value=(p/'rom',p,{})),mock.patch.object(core,'scan',return_value=[]),mock.patch.object(engine,'deploy_one') as deploy:
                with self.assertRaises(ValueError):
                    core.operate('rom','adb',['testF'],'flash',False,p,lambda *a:None,confirmed=True)
            deploy.assert_not_called()

    def test_failed_device_stops_batch_and_restores_engine(self):
        original=engine.Device
        with tempfile.TemporaryDirectory() as directory:
            p=Path(directory)
            with mock.patch.object(core,'prepare_package',return_value=(p/'rom',p,{})),mock.patch.object(core,'scan',return_value=[F,N]),mock.patch.object(engine,'deploy_one',return_value={'serial':'testF','status':'FAILED','error':'test'}) as deploy:
                r=core.operate('rom','adb',['testF','testN'],'flash',False,p,lambda *a:None,confirmed=True)
            self.assertEqual(len(r),1);self.assertEqual(deploy.call_count,1)
            self.assertEqual(deploy.call_args.args[1],'testF')
            self.assertIs(engine.Device,original)

    def test_default_flash_cannot_repartition_or_reuse_userdata(self):
        with tempfile.TemporaryDirectory() as directory:
            p=Path(directory)
            with mock.patch.object(core,'prepare_package',return_value=(p/'rom',p,{})),mock.patch.object(core,'scan',return_value=[F]),mock.patch.object(engine,'deploy_one',return_value={'status':'SETUP_REQUIRED'}) as deploy:
                core.operate('rom','adb',['testF'],'flash',False,p,lambda *a:None,confirmed=True)
            args=deploy.call_args.args[0]
            self.assertTrue(args.flash and args.fresh)
            self.assertFalse(args.prepare_layout or args.use_prepared_data)
            self.assertEqual(args.expected_sha256,core.ROM_SHA256)

    def test_scan_never_reboots_formats_or_trusts_public_model(self):
        with mock.patch.object(core,'adb_run',side_effect=['List of devices attached\ntestF device model:SM_S947B', 'SM-G965F\nG965FXXUHFVG6\n26']) as run:
            result=core.scan('adb')
        self.assertTrue(result[0].eligible);self.assertEqual(result[0].model,'SM-G965F')
        self.assertEqual(run.call_count,2)
        self.assertEqual(run.call_args_list[1].args[1][:3],['-s','testF','shell'])
        self.assertNotIn('reboot',run.call_args_list[1].args[1][-1])

    def test_cancel_in_real_tk_ui_never_starts_worker(self):
        root=ui.Installer();root.withdraw()
        try:
            with tempfile.TemporaryDirectory() as directory:
                p=Path(directory);rom=p/'rom.zip';rom.write_bytes(b'test');adb=p/'adb.exe';adb.write_bytes(b'test')
                root.rom.set(str(rom));root.adb.set(str(adb));root.phones=[F];root.selected={'testF'}
                with mock.patch.object(ui.messagebox,'askyesno',return_value=False),mock.patch.object(core,'operate') as operate,mock.patch.object(core,'new_log_dir') as logs:
                    root.start('flash')
                operate.assert_not_called();logs.assert_not_called();self.assertFalse(root.busy)
        finally:root.destroy()

    def test_external_rom_requires_second_typed_confirmation(self):
        root=ui.Installer();root.withdraw()
        try:
            with tempfile.TemporaryDirectory() as directory:
                p=Path(directory);rom=p/'external.zip';rom.write_bytes(b'x');adb=p/'adb.exe';adb.write_bytes(b'test')
                root.mode.set('external');root.mode_changed();root.rom.set(str(rom));root.adb.set(str(adb));root.phones=[F];root.selected={'testF'}
                with mock.patch.object(ui.messagebox,'askyesno',return_value=True),mock.patch.object(ui.simpledialog,'askstring',return_value='YES'),mock.patch.object(core,'operate') as operate,mock.patch.object(core,'new_log_dir') as logs:
                    root.start('flash')
                operate.assert_not_called();logs.assert_not_called();self.assertFalse(root.busy)
        finally:root.destroy()


if __name__=='__main__':unittest.main(verbosity=2)
