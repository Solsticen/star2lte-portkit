"""Read code constants and firmware inventory; never load/modify a trustlet."""
import json
from pathlib import Path
import struct
kit = Path('/home/mkla1111/s9-port-build/port-kit')
un1ca = kit / 'workspace/un1ca'
def read_virtual(path, address, size):
    data = path.read_bytes()
    phoff = struct.unpack_from('<Q', data, 32)[0]
    phsize, phnum = struct.unpack_from('<HH', data, 54)
    for i in range(phnum):
        kind, flags, off, vaddr, paddr, fsize, msize, align = struct.unpack_from('<IIQQQQQQ', data, phoff+i*phsize)
        if kind == 1 and vaddr <= address and address+size <= vaddr+fsize:
            return data[off+address-vaddr:off+address-vaddr+size]
    raise ValueError('Virtual address outside mapped segment')
stock = un1ca / 'out/fw/SM-G965F_PHN/system/system/lib64/libsec_semTlc.so'
backend = un1ca / 'out/target/star2lte/work_dir/vendor/lib64/libsec_semHalTlc.so'
# Addresses verified at mcOpenSession argument setup in saved disassembly.
original_uuid = read_virtual(stock, 0x1f95, 16).hex()
backend_uuid = read_virtual(backend, 0x2806, 16).hex()
findings = {}
for name, uuid in [('stock', original_uuid), ('backend', backend_uuid)]:
    findings[name] = {'uuid_bytes': uuid}
    for tree in ['out/fw/SM-G965F_PHN', 'out/target/star2lte/work_dir']:
        paths = [str(p.relative_to(un1ca/tree)) for p in (un1ca/tree).rglob('*')
                 if p.is_file() and p.name.lower().startswith(uuid)]
        findings[name][tree] = paths
report = {'uuids_equal': original_uuid == backend_uuid, 'findings': findings,
          'scope': 'Code constants + saved firmware file inventory only; no device secure storage or TA operations'}
(kit/'inspect/sem-hidl-frontend/ta-uuid-audit.json').write_text(json.dumps(report, indent=2))
print(json.dumps(report, indent=2))
