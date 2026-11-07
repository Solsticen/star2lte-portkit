"""Safety-boundary tests for a destructive multi-device installer."""
import contextlib, hashlib, importlib.util, io, json, pathlib, tempfile, unittest, zipfile
from unittest import mock
source=pathlib.Path(__file__).with_name('deploy-universal.py')
spec=importlib.util.spec_from_file_location('deployment',source);d=importlib.util.module_from_spec(spec);spec.loader.exec_module(d)

class DeploymentGates(unittest.TestCase):
    def test_mismatched_physical_loader_rejected(self):
        with self.assertRaises(ValueError):d.validate_identity({'ro.boot.em.model':'SM-G965N','ro.bootloader':'G965FXXUHFVG6','ro.boot.revision':'26'})
    def test_public_s26_does_not_select_profile(self):
        self.assertEqual(d.validate_identity({'ro.boot.em.model':'SM-G965F','ro.bootloader':'G965FXXUHFVG6','ro.boot.revision':'26','ro.product.model':'SM-S947B'}),'SM-G965F')
    def test_unsupported_revision_rejected(self):
        with self.assertRaises(ValueError):d.validate_identity({'ro.boot.em.model':'SM-G965F','ro.bootloader':'G965FXXUHFVG6','ro.boot.revision':'24'})
    def test_serial_cannot_escape_log_directory(self):
        for serial in ('../other','a/b','a;reboot',''):
            with self.assertRaises(ValueError):d.safe_serial(serial)
    def test_flash_without_fresh_fails_before_package_or_adb(self):
        with contextlib.redirect_stderr(io.StringIO()),self.assertRaises(SystemExit) as error:d.main(['--flash','--serial','example'])
        self.assertEqual(error.exception.code,2)
    def test_conflicting_operation_fails_before_package_or_adb(self):
        with contextlib.redirect_stderr(io.StringIO()),self.assertRaises(SystemExit) as error:d.main(['--flash','--fresh','--verify-reboot','--serial','example'])
        self.assertEqual(error.exception.code,2)
    def test_prepared_data_requires_explicit_flash_and_fresh(self):
        with contextlib.redirect_stderr(io.StringIO()),self.assertRaises(SystemExit) as error:d.main(['--use-prepared-data','--serial','example'])
        self.assertEqual(error.exception.code,2)
    def test_recovery_script_uses_ramdisk_tmpdir(self):
        with tempfile.TemporaryDirectory() as directory:
            device=d.Device('adb','example',pathlib.Path(directory))
            response=mock.Mock(returncode=0,stdout='OK',stderr='')
            with mock.patch.object(d.subprocess,'run',return_value=response) as called:
                device.run('shell','/sbin/sh','/tmp/portkit-universal/preflight.sh')
            self.assertEqual(called.call_args.args[0],['adb','-s','example','shell','env','TMPDIR=/tmp','/sbin/sh','/tmp/portkit-universal/preflight.sh'])
    def test_boot_wait_tolerates_readonly_transitional_failure(self):
        with tempfile.TemporaryDirectory() as directory:
            device=d.Device('adb','example',pathlib.Path(directory))
            with mock.patch.object(device,'run',side_effect=['device','','device','1']) as calls,mock.patch.object(d.time,'sleep'):
                device.wait_boot(30)
            self.assertEqual([call.args for call in calls.call_args_list],[('get-state',),('shell','getprop','sys.boot_completed'),('get-state',),('shell','getprop','sys.boot_completed')])
    def test_corrupt_package_rejected_before_extraction(self):
        with tempfile.TemporaryDirectory() as directory:
            root=pathlib.Path(directory);p=root/'test.zip';p.write_bytes(b'not trusted')
            with self.assertRaises(ValueError):d.inspect_package(p,'0'*64,root/'stage')
            self.assertFalse((root/'stage').exists())
    def test_wrong_staging_zip_path_rejected_before_extraction(self):
        with tempfile.TemporaryDirectory() as directory:
            root=pathlib.Path(directory);p=root/'test.zip'
            manifest={'userdata_included':False,'protected_state_included':False,
                      'payloads':dict.fromkeys(['system','vendor','odm'],{}),
                      'boots':dict.fromkeys(['SM-G965F','SM-G965N'],{})}
            with zipfile.ZipFile(p,'w') as z:
                z.writestr('portkit/build-manifest.json',json.dumps(manifest))
                z.writestr('portkit/stage-check.sh','/data/media/0/wrong-release.zip')
            with self.assertRaisesRegex(ValueError,'Fresh staging ZIP path'):
                d.inspect_package(p,hashlib.sha256(p.read_bytes()).hexdigest(),root/'stage')
            self.assertFalse((root/'stage'/'build-manifest.json').exists())
    def test_unapproved_profile_or_wrong_offset_rejected(self):
        for profile in ({'id':'custom-s947b-u720h','public_model':'SM-S947B','public_device':'m2s','public_product':'m2sxxx','uptime_offset_seconds':2592000},
                        {'id':'custom-s947b-u14d','public_model':'SM-S947B','public_device':'m2s','public_product':'m2sxxx','uptime_offset_seconds':604800}):
            with tempfile.TemporaryDirectory() as directory:
                root=pathlib.Path(directory);p=root/'test.zip'
                manifest={'userdata_included':False,'protected_state_included':False,
                          'payloads':dict.fromkeys(['system','vendor','odm'],{}),
                          'boots':dict.fromkeys(['SM-G965F','SM-G965N'],{}),'profile':profile}
                with zipfile.ZipFile(p,'w') as z:z.writestr('portkit/build-manifest.json',json.dumps(manifest))
                with self.assertRaises(ValueError):d.inspect_package(p,hashlib.sha256(p.read_bytes()).hexdigest(),root/'stage')
    def test_custom_public_model_does_not_bypass_physical_bootloader_check(self):
        with self.assertRaises(ValueError):
            d.validate_identity({'ro.boot.em.model':'SM-S947B','ro.bootloader':'S947BXXS4AZHA','ro.boot.revision':'26','ro.product.model':'SM-S947B'})
    def test_private_state_and_path_traversal_rejected(self):
        for entry in ('efs.img','portkit/efs.img','portkit/../escape'):
            with tempfile.TemporaryDirectory() as directory:
                root=pathlib.Path(directory);p=root/'test.zip'
                with zipfile.ZipFile(p,'w') as z:z.writestr(entry,b'forbidden')
                with self.assertRaises(ValueError):d.inspect_package(p,hashlib.sha256(p.read_bytes()).hexdigest(),root/'stage')
                self.assertFalse((root/'stage'/'escape').exists())

if __name__=='__main__':unittest.main(verbosity=2)
