"""Build a G965N OTA from hash-locked, tested OS snapshots and KOR kernel."""
import gzip
import hashlib
import json
import os
import shutil
import struct
import subprocess
import zipfile
from pathlib import Path

K = Path('/home/mkla1111/s9-port-build/port-kit')
U = K / 'workspace/un1ca'
R = K / 'workspace/fresh-g965n'
I = R / 'input'
W = R / 'images'
M = R / 'mounts'
P = R / 'payload'
for directory in (W, M, P):
    directory.mkdir(parents=True, exist_ok=True)

def digest(path):
    h = hashlib.sha256()
    with path.open('rb') as stream:
        while block := stream.read(8 * 1024 * 1024):
            h.update(block)
    return h.hexdigest()

def run(*command):
    print('RUN', command[0], command[1] if len(command) > 1 else '', flush=True)
    subprocess.run(list(map(str, command)), check=True)

baseline = {}
for name, size in [('system', 9961472000), ('vendor', 1363148800), ('odm', 734003200), ('boot', 57671680)]:
    record = json.loads((I / (name + '.img.json')).read_text(encoding='utf-8-sig'))
    if record['model'] != 'SM-G965F' or record['size'] != size:
        raise RuntimeError('Wrong snapshot source/size: ' + name)
    raw = I / (name + '.img')
    if not raw.exists():
        with gzip.open(str(raw) + '.gz', 'rb') as source, raw.open('xb') as dest:
            shutil.copyfileobj(source, dest, 8 * 1024 * 1024)
    if raw.stat().st_size != size or digest(raw) != record['sha256']:
        raise RuntimeError('Snapshot hash mismatch: ' + name)
    baseline[name] = {'size': size, 'sha256': record['sha256']}
    if name != 'boot':
        run('cp', '--reflink=auto', raw, W / (name + '.img'))

mounts = {}
changes = []
try:
    for name in ('system', 'vendor', 'odm'):
        mount = M / name
        mount.mkdir(exist_ok=True)
        run('sudo', '-n', 'mount', '-o', 'loop,rw', W / (name + '.img'), mount)
        mounts[name] = mount
    system = mounts['system']
    checks = {
        system / 'system/framework/services.jar': '3fbc61950b2478e61b00bfba73f21501e0a080bf8e2dcd5ae0b3e14d601daae8',
        system / 'system/etc/init/portkit-sf-cpuset.rc': '4b6953de3ee609c6bcdda5d7349b90c0e800d3d24e8c79b0ba5b163789748247',
        system / 'system/bin/init': '1d84c4adb9e447596f63d93fc36cb57606d98d62518a9ae6b11bbabd55e5fabf',
        system / 'system/bin/apexd': '214f4e1dbfc879aca0d35c3e6a4c899a2bf9337478a86aa61bbd760f3b51ffce',
    }
    for path, expected in checks.items():
        if digest(path) != expected:
            raise RuntimeError('Tested boot-stack mismatch: ' + str(path))
    prop_paths = []
    for mount in mounts.values():
        prop_paths.extend(path for path in mount.rglob('build.prop') if path.is_file() and not path.is_symlink())
    for path in prop_paths:
        text = path.read_text()
        # Hardware product fields follow the actual N target. Preserve legacy
        # vendor/ODM build provenance rather than invent an N stock build ID.
        if str(path.relative_to(M)).startswith(('vendor/', 'odm/')):
            after = '\n'.join(line.replace('SM-G965F', 'SM-G965N').replace('star2ltexx', 'star2lteks')
                              if line.startswith('ro.product.') else line
                              for line in text.splitlines()) + '\n'
        else:
            after = text.replace('SM-G965F', 'SM-G965N').replace('star2ltexx', 'star2lteks')
        if text == after:
            continue
        relative = str(path.relative_to(M))
        before_stat = path.stat()
        before_attrs = {attr: os.getxattr(path, attr) for attr in os.listxattr(path)}
        # Root child writes in place; no inode replacement or xattr loss.
        temp = R / 'prop-next.txt'
        temp.write_text(after)
        run('sudo', '-n', 'python3', '-c',
            'import sys; p=sys.argv[1]; b=open(sys.argv[2],"rb").read(); f=open(p,"wb"); f.write(b); f.flush(); import os; os.fsync(f.fileno()); f.close()', path, temp)
        final_stat = path.stat()
        final_attrs = {attr: os.getxattr(path, attr) for attr in os.listxattr(path)}
        if (before_stat.st_ino, before_stat.st_uid, before_stat.st_gid, before_stat.st_mode, before_attrs) != (
                final_stat.st_ino, final_stat.st_uid, final_stat.st_gid, final_stat.st_mode, final_attrs):
            raise RuntimeError('Property metadata changed: ' + relative)
        changes.append({'path': relative, 'before': hashlib.sha256(text.encode()).hexdigest(), 'after': digest(path)})
    props = dict(line.split('=', 1) for line in (system / 'system/build.prop').read_text().splitlines() if '=' in line and not line.startswith('#'))
    if props.get('ro.product.model') != 'SM-G965N' or props.get('ro.build.version.sdk') != '36':
        raise RuntimeError('N identity/API contract failed')
    for path in prop_paths:
        text = path.read_text()
        for line in text.splitlines():
            if line.startswith('ro.product.') and any(value in line for value in ('SM-G965F', 'SM-S947B', 'm2sxxx', 'r12s')):
                raise RuntimeError('Donor/F public identity survived: ' + str(path) + ': ' + line)
    for path, expected in checks.items():
        if digest(path) != expected:
            raise RuntimeError('Boot-stack changed during identity edit')
    # Preserve the tested Android OS/patch header; replace only kernel/DTBH.
    template = (I / 'boot.img').read_bytes()
    fields = struct.unpack_from('<10I', template, 8)
    page = fields[7]
    align = lambda length: (length + page - 1) // page * page
    if template[:8] != b'ANDROID!' or page != 2048 or fields[4] != 0:
        raise RuntimeError('Unexpected tested boot layout')
    kernel = Path('/home/mkla1111/s9-kernel-out-fresh-g965n/arch/arm64/boot/Image').read_bytes()
    dtb = Path('/home/mkla1111/s9-kernel-out-fresh-g965n/arch/arm64/boot/dtb.img').read_bytes()
    config_path = Path('/home/mkla1111/s9-kernel-out-fresh-g965n/.config')
    config = config_path.read_bytes()
    if hashlib.sha256(kernel).hexdigest() != '8d7dacf0c431afc4fc5ec98f67ef49c54814b7506790db9fef3d47091459fcb7':
        raise RuntimeError('N kernel drift')
    if hashlib.sha256(dtb).hexdigest() != '164b1f694a620d64cb7fc79ed8ae17fcad164d9b063237b48c56b1d1ed0eccd8':
        raise RuntimeError('N DTBH drift')
    embedded = kernel[kernel.index(b'IKCFG_ST') + 8:kernel.index(b'IKCFG_ED')]
    if gzip.decompress(embedded) != config or b'CONFIG_MACH_EXYNOS9810_STAR2LTE_KOR=y\n' not in config:
        raise RuntimeError('N embedded config mismatch')
    for forbidden in (b'CONFIG_KSU=y\n', b'CONFIG_ALWAYS_PERMISSIVE=y\n'):
        if forbidden in config:
            raise RuntimeError('Untrusted kernel option')
    old = b'androidboot.selinux=permissive'
    if struct.unpack_from('<3I', dtb) != (0x48425444, 2, 2):
        raise RuntimeError('Unexpected KOR DTBH table')
    for index in range(2):
        row = struct.unpack_from('<8I', dtb, 12 + 32 * index)
        if row[0] != 0x2652 or row[3:5] != (26, 255):
            raise RuntimeError('DTBH does not cover target hardware revision 26')
        tree = dtb[row[5]:row[5] + row[6]]
        if tree[:4] != b'\xd0\x0d\xfe\xed' or tree.count(old) != 1:
            raise RuntimeError('Unexpected SELinux bootargs in KOR device tree')
    if dtb.count(old) != 2:
        raise RuntimeError('Unexpected N DTB SELinux field count')
    dtb = dtb.replace(old, b'androidboot.selinux=enforcing ')
    ramdisk_offset = page + align(fields[0])
    ramdisk = template[ramdisk_offset:ramdisk_offset + fields[2]]
    header = bytearray(template[:page])
    struct.pack_into('<I', header, 8, len(kernel))
    struct.pack_into('<I', header, 40, len(dtb))
    identifier = hashlib.sha1()
    for part in (kernel, ramdisk, b'', dtb):
        identifier.update(part)
        identifier.update(struct.pack('<I', len(part)))
    header[576:608] = identifier.digest() + bytes(12)
    boot = bytes(header)
    for part in (kernel, ramdisk, dtb):
        boot += part + bytes(align(len(part)) - len(part))
    boot += b'SEANDROIDENFORCE'
    if len(boot) >= 57671680:
        raise RuntimeError('BOOT partition overflow')
    (P / 'boot.img').write_bytes(boot)
    os_header = struct.unpack_from('<I', header, 44)[0]
    if os_header >> 25 != 16:
        raise RuntimeError('BOOT OS major mismatch')
finally:
    for mount in reversed(list(mounts.values())):
        run('sudo', '-n', 'umount', mount)

payloads = {'boot': {'size': len(boot), 'sha256': digest(P / 'boot.img')}}
for name in ('system', 'vendor', 'odm'):
    image = W / (name + '.img')
    payloads[name] = {'size': image.stat().st_size, 'sha256': digest(image)}
    blocks = image.stat().st_size // 4096
    (P / (name + '.transfer.list')).write_text(f'4\n{blocks}\n0\n0\nnew 2,0,{blocks}\n')
    (P / (name + '.patch.dat')).write_bytes(b'')
    # Explicit window; stdin avoids the CLI's file-size hint so the same
    # streaming settings produce identical bytes with the Python encoder.
    encoder = subprocess.Popen(['brotli', '-f', '-q', '4', '-w', '22', '-o', str(P / (name + '.new.dat.br'))], stdin=subprocess.PIPE)
    with image.open('rb') as source:
        shutil.copyfileobj(source, encoder.stdin, 65536)
    encoder.stdin.close()
    if encoder.wait() != 0:
        raise RuntimeError('Brotli compression failed')
    payloads[name]['compressed_sha256'] = digest(P / (name + '.new.dat.br'))
record = {'profile': 'star2lte-g965n-tested-snapshot-v4', 'model': 'SM-G965N',
          'source_type': 'Tested read-only OS snapshot; source-built KOR kernel',
          'baseline': baseline, 'property_changes': changes, 'payloads': payloads,
          'kernel_source_commit': '914eabe7b6799ab0eb159360a5f9731dd50d0f1d',
          'kernel_config_sha256': hashlib.sha256(config).hexdigest(),
          'kernel_sha256': hashlib.sha256(kernel).hexdigest(),
          'ramdisk_sha256': hashlib.sha256(ramdisk).hexdigest(),
          'dtb_enforcing_sha256': hashlib.sha256(dtb).hexdigest(),
          'boot_os_header': os_header, 'system_fingerprint': props.get('ro.build.fingerprint'),
          'clean_source_rebuild': False, 'fresh_boot_tested': False}
(R / 'build-manifest.json').write_text(json.dumps(record, indent=2))
print('FRESH_G965N_IMAGES_AND_DAT_READY', flush=True)
