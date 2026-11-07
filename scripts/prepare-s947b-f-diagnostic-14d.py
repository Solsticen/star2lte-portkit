"""Derive the F diagnostic from the final 14-day manifest hashes/sizes."""
from pathlib import Path
import json
K=Path('/home/mkla1111/s9-port-build/port-kit')
R=K/'workspace/custom-s947b-u14d-20261007'
manifest=json.loads((R/'build-manifest.json').read_text())
entry=manifest['boots']['SM-G965F']
code=(K/'scripts/prepare-s947b-f-diagnostic.py').read_text()
code=code.replace('custom-s947b-u7d-20261007','custom-s947b-u14d-20261007')
code=code.replace('0771bee0cd49197b6f6763165a7f9e79608157393cee7dd926167ffdb2ec000f',entry['sha256'])
old="'[ \"$(head -c 38973456 \"$B\" | sha256sum | cut -d \" \" -f1)\" = "+entry['sha256']+" ]'"
new=old.replace('head -c 38973456','head -c '+str(entry['size']))
assert old in code;code=code.replace(old,new)
exec(compile(code,'prepare-s947b-f-diagnostic.py[14d]','exec'))
