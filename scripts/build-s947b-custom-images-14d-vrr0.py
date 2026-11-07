"""Reuse the audited image/BOOT builder with isolated custom inputs."""
from pathlib import Path
import hashlib

K=Path('/home/mkla1111/s9-port-build/port-kit')
source=K/'scripts/build-universal-clean-images.py'
code=source.read_text()
def change(old,new):
    global code
    assert code.count(old)==1,(old,code.count(old))
    code=code.replace(old,new)
change("R=K/'workspace/universal-fn'","R=K/'workspace/custom-s947b-u14d-vrr0-20261007'")
change('for part,size in sizes.items():',"for part,size in [('system',sizes['system'])]:")
change("'portkit/universal-fn/20261007/'","'portkit/custom-s947b-u14d/20261007/'")
change("'portkit/universal-fn/dirhash/'","'portkit/custom-s947b-u14d/dirhash/'")
change("'-T','1791327600'","'-T',str(record['profile']['build_epoch'])")
change("# Reuse the exact accepted OS ramdisk and header, not any user device state.",'''# Vendor/ODM are unchanged immutable clean-build payloads, not phone dumps.
import time
exitfile=R/'kernel-build.exit'
while not exitfile.exists():
    print('WAITING_FOR_CUSTOM_F_N_KERNELS',flush=True)
    time.sleep(10)
assert exitfile.read_text().strip()=='0', 'Custom kernel build failed'
base=K/'workspace/universal-fn'
baseline=json.loads((base/'build-manifest.json').read_text())
for part in ('vendor','odm'):
    run('cp','--reflink=auto',base/'images'/(part+'.img'),R/'images'/(part+'.img'))
    assert sha(R/'images'/(part+'.img'))==baseline['payloads'][part]['sha256']
    payloads[part]=baseline['payloads'][part].copy()
    payloads[part]['source']='Unchanged immutable universal clean-build artifact'
    run('cp','--reflink=auto',base/'payload'/(part+'.new.dat.br'),R/'payload'/(part+'.new.dat.br'))
    assert sha(R/'payload'/(part+'.new.dat.br'))==payloads[part]['compressed_sha256']

# Reuse the exact accepted OS ramdisk and header, not any user device state.''')
change("'s9-kernel-out-diag2'","'s9-kernel-out-s947b-u14d-20261007-G965F'")
change("'s9-kernel-out-fresh-g965n'","'s9-kernel-out-s947b-u14d-20261007-G965N'")
change("assert embedded==config and ('CONFIG_'+machine+'=y\\n').encode() in config",
       "assert embedded==config and ('CONFIG_'+machine+'=y\\n').encode() in config\n    assert b'CONFIG_PORTKIT_BOOT_UPTIME_OFFSET_SECONDS=1209600\\n' in config")
(K/'workspace/custom-s947b-u14d-vrr0-20261007/image-builder-expanded.py').write_text(code)
exec(compile(code,str(source)+'[custom-profile]','exec'))
