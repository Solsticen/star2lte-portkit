from pathlib import Path
K=Path('/home/mkla1111/s9-port-build/port-kit')
code=(K/'scripts/build-identity-time-probe.py').read_text().replace('custom-s947b-u7d-20261007','custom-s947b-u14d-20261007')
exec(compile(code,'build-identity-time-probe.py[14d]','exec'))
