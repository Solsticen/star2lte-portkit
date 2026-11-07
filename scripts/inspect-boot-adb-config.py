from pathlib import Path
import gzip
import hashlib
import lzma
import re
import struct

base = Path(__file__).resolve().parents[2]
raw = (base / 'outputs/debug-20261004/UN1CA-diag2-os16-202608.img').read_bytes()
assert hashlib.sha256(raw).hexdigest() == 'a48e442a33063051adb3cd84b1eeff89b68f65f96415033b2a6b01ef8494b633'
fields = struct.unpack_from('<10I', raw, 8)
page = fields[7]
align = lambda n: (n + page - 1) // page * page
start = page + align(fields[0])
packed = raw[start:start + fields[2]]
cpio = gzip.decompress(packed) if packed.startswith(b'\x1f\x8b') else lzma.decompress(packed, format=lzma.FORMAT_ALONE)
out = base / 'outputs/debug-20261005/boot-ramdisk-config'
out.mkdir(exist_ok=True)
pos = 0
while pos < len(cpio):
    assert cpio[pos:pos+6] in (b'070701', b'070702')
    nums = [int(cpio[pos+6+i*8:pos+14+i*8], 16) for i in range(13)]
    size, namesize = nums[6], nums[11]
    name = cpio[pos+110:pos+110+namesize-1].decode()
    data_start = (pos + 110 + namesize + 3) & ~3
    data = cpio[data_start:data_start+size]
    if name == 'TRAILER!!!':
        break
    if (name.endswith(('.rc', '.prop', 'prop.default')) or name in ('init', 'dpolicy')) and (nums[1] & 0o170000) == 0o100000:
        assert not Path(name).is_absolute() and '..' not in Path(name).parts
        dest = out / name
        dest.parent.mkdir(parents=True, exist_ok=True)
        dest.write_bytes(data)
        if name == 'init':
            print('BOOT_INIT_SHA256', hashlib.sha256(data).hexdigest())
            for value in re.findall(rb'[\x20-\x7e]{8,}', data):
                if any(token in value.lower() for token in (b'magisk', b'ro.secure', b'adb.root', b'adb_debug', b'dpolicy', b'force_debuggable')):
                    print(value.decode()[:240])
            pos = (data_start + size + 3) & ~3
            continue
        for lineno, line in enumerate(data.decode(errors='replace').splitlines(), 1):
            if re.search(r'ro\.secure|service\.adb\.root|init\.recovery|prop\.default|default\.prop', line):
                print(f'{name}:{lineno}:{line}')
    pos = (data_start + size + 3) & ~3
