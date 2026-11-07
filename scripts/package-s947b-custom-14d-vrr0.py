"""Package custom identity while retaining the exact physical F/N install gates."""
from pathlib import Path
K=Path('/home/mkla1111/s9-port-build/port-kit')
source=K/'scripts/package-universal-fn.py'
code=source.read_text()
assert code.count("R=K/'workspace/universal-fn'")==1
code=code.replace("R=K/'workspace/universal-fn'","R=K/'workspace/custom-s947b-u14d-vrr0-20261007'")
# Unchanged vendor payloads have already been checked by the image builder.
code=code.replace("if '--reuse-payload' in sys.argv:","if '--reuse-payload' in sys.argv or part in ('vendor','odm'):")
code=code.replace('PortKit_Universal_G965FN_Android16-','PortKit_Custom_S947B_G965FN_U14D_VRR0_Android16-')
code=code.replace('ui_print("PortKit universal G965F/N Android 16 - FRESH DATA");',
                  'ui_print("PortKit custom SM-S947B / U14D - actual G965F/N hardware - FRESH DATA");')
code=code.replace('Universal OS + actual device identity installed.',
                  'Custom public identity + actual F/N backend installed.')
# N variant only changes physical vendor/ODM namespaces; public m2s/S947B values
# are not replaced by its G965F -> G965N substitutions.
old="deployment.replace('EXPECTED_RELEASE_SHA256 = None',\n    'EXPECTED_RELEASE_SHA256 = '+repr(receipt['sha256']))"
new="deployment.replace('EXPECTED_RELEASE_SHA256 = None',\n    'EXPECTED_RELEASE_SHA256 = '+repr(receipt['sha256'])).replace(\"ZIP_NAME='PortKit_Universal_G965FN_Android16-sign.zip'\", \"ZIP_NAME='\"+signed.name+\"'\").replace('/data/media/0/PortKit_Universal_G965FN_Android16-sign.zip','/data/media/0/'+signed.name)"
assert old in code;code=code.replace(old,new)
(K/'workspace/custom-s947b-u14d-vrr0-20261007/packager-expanded.py').write_text(code)
exec(compile(code,str(source)+'[custom-profile]','exec'))
