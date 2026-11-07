"""Build a separate UI pinned only to the custom S947B/U14D ROM."""
from pathlib import Path
import shutil

root=Path(__file__).resolve().parents[2]
release=root/'outputs/custom-s947b-u14d-vrr0-20261007'
(release/'bootstrap').mkdir(exist_ok=True)
shutil.copy2(root/'outputs/universal-fn-20261007/bootstrap/sgdisk-static',release/'bootstrap/sgdisk-static')
source=root/'port-kit/scripts/build-installer-ui.py'
code=source.read_text(encoding="utf-8")
code=code.replace("'outputs/universal-fn-20261007'","'outputs/custom-s947b-u14d-vrr0-20261007'")
code=code.replace("'work/installer-ui-build'","'work/installer-s947b-u14d-vrr0-ui-build'")
code=code.replace('e5f54f2dc0e53d7a138545ad7126e0ecf612953ab980b1601cbf688c6d946333',
                  'b229ea6a5f2d83836697b7e40a2bfebbeaf868532235da1084873188b1424851')
code=code.replace('PortKit-Installer','PortKit-S947B-U14D-VRR0-Installer')
anchor="subprocess.run([sys.executable,'-m','PyInstaller'"
assert code.count(anchor)==1
prefix='''# Patch generated copies only; standard-release sources/artifacts remain.
p=build/'portkit_deploy.py'
data=p.read_text(encoding='utf-8').replace('PortKit_Universal_G965FN_Android16-sign.zip',
                          'PortKit_Custom_S947B_G965FN_U14D_VRR0_Android16-sign.zip')
p.write_text(data,encoding='utf-8')
p=build/'portkit_installer_core.py'
p.write_text(p.read_text(encoding='utf-8').replace('e5f54f2dc0e53d7a138545ad7126e0ecf612953ab980b1601cbf688c6d946333',
 'b229ea6a5f2d83836697b7e40a2bfebbeaf868532235da1084873188b1424851'),encoding='utf-8')
p=build/'portkit_installer.py'
data=p.read_text(encoding='utf-8').replace('PortKit Installer • Galaxy S9+ F/N','PortKit Custom • SM-S947B / U14D / VRR0')
data=data.replace('Android 16 / One UI 8  •  Galaxy S9+ SM-G965F / SM-G965N',
 'Galaxy S26+ / SM-S947B  •  Uptime từ 14 ngày  •  Cài trên S9+ F/N')
data=data.replace('ROM: {Path(self.rom.get()).name}\\n{note}',
 'ROM: {Path(self.rom.get()).name}\\nProfile: SM-S947B / Galaxy S26+, uptime bắt đầu 14 ngày.\\n{note}')
p.write_text(data,encoding='utf-8')
'''
code=code.replace(anchor,prefix+anchor)
exec(compile(code,str(source)+'[custom-s947b]','exec'))
