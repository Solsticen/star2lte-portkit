"""GUI adapter for the pinned, validated universal deployment engine."""
from dataclasses import dataclass
from pathlib import Path
from types import SimpleNamespace
import datetime
import hashlib
import json
import math
import os
import re
import subprocess
import sys
import threading
import time
import zipfile
import portkit_deploy as engine

ROM_SHA256 = 'e5f54f2dc0e53d7a138545ad7126e0ecf612953ab980b1601cbf688c6d946333'
HELPER_SHA256 = '559e4ebc2fea520f897cf0382bbedd1b7e64d58b819c20c1b52e4b1b43a17631'
EXTERNAL_CHUNK_COUNT = 8
EXTERNAL_TRANSFER_CHUNK_BYTES = 32 * 1024 * 1024
EXTERNAL_REMOTE = '/data/media/0/PortKit-External'
EXTERNAL_SUPPORTED_MODELS = set(engine.MODELS)
EXTERNAL_STORAGE_FILESYSTEMS = {'exfat', 'ext4', 'f2fs', 'ntfs', 'ntfs3', 'fuseblk', 'vfat'}
# This one UN1CA archive has a known, read-only layout preflight and a
# hash-pinned post-install formatter. It may stage in userdata only when the
# preflight proves the ROM will not repartition that userdata during install.
UN1CA_G965F_SHA256 = '41a666c005031115d563475246bbe2722d55b3b391027d70d0500318a1bd7162'
UN1CA_PREFLIGHT_SHA256 = '7a4bf16e28c66c938774422df3b598b0154aba30b688c15a3ec5b03d9e1445af'
UN1CA_FORMAT_HELPER_SHA256 = '5a5ffc2caf2c019f1c4754ea62591c4acf82ce225ec1872f9300904f9401b7bf'
UN1CA_FS_TYPE_SHA256 = '136171df9b87fe9ca3f4166b452f15939c71b643a080c80152bbc1da0ba30c61'
_operation_lock = threading.Lock()


def app_dir():
    return Path(sys.executable).parent if getattr(sys, 'frozen', False) else Path(__file__).resolve().parent


def log_base():
    return Path(os.environ.get('LOCALAPPDATA', str(Path.home()))) / 'PortKit' / 'logs'


def new_log_dir():
    stamp = datetime.datetime.now().strftime('%Y%m%d-%H%M%S-%f')
    p = log_base() / stamp
    p.mkdir(parents=True, exist_ok=False)
    return p


def adb_run(adb, args, timeout=12):
    r = subprocess.run([str(adb), *args], capture_output=True, text=True,
                       encoding='utf-8', errors='replace', timeout=timeout,
                       creationflags=subprocess.CREATE_NO_WINDOW if os.name == 'nt' else 0)
    if r.returncode:
        raise RuntimeError(r.stderr.strip() or 'ADB không phản hồi thành công.')
    return r.stdout.strip()


@dataclass(frozen=True)
class Phone:
    serial: str
    state: str
    model: str = ''
    bootloader: str = ''
    revision: str = ''
    error: str = ''

    @property
    def eligible(self):
        if self.state not in ('device', 'recovery') or self.error:
            return False
        try:
            engine.validate_identity({'ro.boot.em.model': self.model,
                                      'ro.bootloader': self.bootloader,
                                      'ro.boot.revision': self.revision})
            engine.safe_serial(self.serial)
            return True
        except ValueError:
            return False


def scan(adb):
    # Scan only reads state/properties; no ROM hash, reboot, or recovery writes.
    listing = adb_run(adb, ['devices', '-l'])
    phones = []
    for line in listing.splitlines()[1:]:
        columns = line.split()
        if len(columns) < 2:
            continue
        serial, state = columns[:2]
        engine.safe_serial(serial)
        if state not in ('device', 'recovery'):
            phones.append(Phone(serial, state, error='Bấm Allow ADB' if state == 'unauthorized' else 'Chưa sẵn sàng'))
            continue
        try:
            values = adb_run(adb, ['-s', serial, 'shell',
                                  'getprop ro.boot.em.model; getprop ro.bootloader; getprop ro.boot.revision'])
            parts = values.splitlines()
            if len(parts) != 3:
                raise RuntimeError('Không đọc đủ model phần cứng.')
            phone = Phone(serial, state, *(p.strip() for p in parts))
            if not phone.eligible:
                phone = Phone(serial, state, *parts, error='Model/bootloader/revision không hỗ trợ')
            phones.append(phone)
        except Exception as exc:
            phones.append(Phone(serial, state, error=str(exc)))
    return phones


def validate_selection(phones, selected, allowed_models=None):
    selected = tuple(selected)
    if not selected or len(set(selected)) != len(selected):
        raise ValueError('Chọn ít nhất một máy, không chọn serial trùng nhau.')
    by_serial = {p.serial: p for p in phones}
    allowed_models = set(allowed_models) if allowed_models is not None else set(engine.MODELS)
    for serial in selected:
        engine.safe_serial(serial)
        if serial not in by_serial or not by_serial[serial].eligible:
            raise ValueError('Máy chưa sẵn sàng hoặc không hỗ trợ: ' + serial)
        if by_serial[serial].model not in allowed_models:
            raise ValueError('ROM ngoài không khai báo hỗ trợ model thật ' + by_serial[serial].model + ': ' + serial)
    return selected


def phase_for(args):
    if not args:
        return 'Đang xử lý'
    if args[0] == 'push':
        return 'Đang truyền ZIP ROM' if str(args[1]).endswith('.zip') else 'Đang chuyển công cụ kiểm tra'
    if args[0] == 'reboot':
        return 'Đang vào TWRP' if len(args) > 1 and args[1] == 'recovery' else 'Đang khởi động Android'
    joined = ' '.join(str(x) for x in args)
    for needle, label in (
        ('--pretend', 'Kiểm phương án layout'), ('--apply', 'Đang thay đổi layout'),
        ('stage-fresh.sh', 'Đang xóa USERDATA và CACHE'),
        ('run-native.sh', 'Đang ghi OS và BOOT — giữ cáp cắm'),
        ('sha256sum', 'Kiểm hash ZIP trên máy'),
        ('preflight.sh', 'Kiểm model và partition layout'),
        ('PortkitKeyPersistenceProbe', 'Kiểm khóa TEE trước/sau reboot'),
        ('sys.boot_completed', 'Chờ Android boot và ADB phản hồi'),
        ('settings get', 'Kiểm thiết lập Android'),
    ):
        if needle in joined:
            return label
    return None


def inspect_external_package(path, stage):
    """Inspect a standard recovery ZIP before offering a clearly untrusted flash path."""
    p = Path(path).resolve()
    if not p.is_file() or p.stat().st_size < 1024:
        raise ValueError('Chọn ZIP recovery bên ngoài đã tải đầy đủ.')
    try:
        with zipfile.ZipFile(p) as z:
            entries = z.infolist()
            names = [entry.filename for entry in entries]
            if len(names) != len(set(names)):
                raise ValueError('ZIP ngoài có tên entry trùng nhau.')
            for name in names:
                item = name.split('/')
                if name.startswith('/') or '\\' in name or '..' in item:
                    raise ValueError('ZIP ngoài có đường dẫn entry không an toàn: ' + name)
            updater = 'META-INF/com/google/android/updater-script'
            binary = 'META-INF/com/google/android/update-binary'
            if updater not in names or binary not in names:
                raise ValueError('Chỉ hỗ trợ ZIP recovery có updater-script và update-binary.')
            script = z.read(updater).decode('utf-8', errors='replace')
            supported = set(re.findall(r'getprop\("ro\.boot\.em\.model"\)\s*==\s*"([^"]+)"', script))
            supported &= EXTERNAL_SUPPORTED_MODELS
            if not supported:
                raise ValueError('Không tìm thấy điều kiện model phần cứng G965F trong updater-script; dừng an toàn.')
            protected = re.compile(r'(^|[/\\s\"=])(?:EFS|PERSIST|PERSISTENT|FRP|RPMB|NV(?:DATA|RAM|ITEMS)?|MODEMST[0-9]*|KEYSTORE|KEYBOX)(?:[./\\s\"=]|$)', re.I)
            if protected.search(script) or any(protected.search(name) for name in names):
                raise ValueError('ZIP ngoài có tham chiếu tới partition/state được bảo vệ (EFS/NV/PERSIST/FRP/RPMB/keystore).')
            stage.mkdir(parents=True, exist_ok=True)
            updater_path = stage / 'external-update-binary'
            updater_path.write_bytes(z.read(binary))
            metadata = z.read('META-INF/com/android/metadata').decode('utf-8', errors='replace') if 'META-INF/com/android/metadata' in names else ''
            build_info = z.read('build_info.txt').decode('utf-8', errors='replace') if 'build_info.txt' in names else ''
            dangerous = {
                'repartition': bool(re.search(r'repartition|sgdisk|parted|sfdisk', script, re.I)),
                'format_userdata': bool(re.search(r'USERDATA|/data|format_data', script, re.I)),
                'write_os_boot': bool(re.search(r'block_image_update|write_raw_image|BOOT|SYSTEM|VENDOR|ODM', script, re.I)),
            }
            archive_sha256 = engine.digest(p)
            known_unica = archive_sha256 == UN1CA_G965F_SHA256
            known_assets = {}
            if known_unica:
                for entry, key, expected_sha256 in (
                    ('exynos9810/preflight.sh', 'known_unica_preflight', UN1CA_PREFLIGHT_SHA256),
                    ('exynos9810/format_partitions.sh', 'known_unica_format_helper', UN1CA_FORMAT_HELPER_SHA256),
                    ('exynos9810/fs_type.prop', 'known_unica_fs_type', UN1CA_FS_TYPE_SHA256),
                ):
                    data = z.read(entry)
                    if hashlib.sha256(data).hexdigest() != expected_sha256:
                        raise ValueError('Payload UN1CA không khớp hash đã kiểm: ' + entry)
                    asset_path = stage / entry.rsplit('/', 1)[-1]
                    asset_path.write_bytes(data)
                    known_assets[key] = asset_path
            return {
                'kind': 'external-recovery-zip',
                'sha256': archive_sha256,
                'size': p.stat().st_size,
                'target_models': sorted(supported),
                'script': script,
                'update_binary': updater_path,
                'metadata': metadata,
                'build_info': build_info,
                'dangerous': dangerous,
                'manifest_title': p.name,
                **known_assets,
            }
    except zipfile.BadZipFile as exc:
        raise ValueError('ZIP recovery ngoài bị hỏng hoặc không đọc được.') from exc


def prepare_package(rom, logs, emit, mode='portkit'):
    p = Path(rom).resolve()
    if not p.is_file():
        raise ValueError('Chọn file ZIP ROM đã tải đủ.')
    if mode == 'external':
        emit('phase', '', 'Kiểm ZIP recovery ngoài và đọc SHA-256 (không có xác thực nhà phát hành)')
        manifest = inspect_external_package(p, logs / 'external')
        warning = 'ROM ngoài: ' + p.name + ' | SHA-256 ' + manifest['sha256'] + ' | model ' + ', '.join(manifest['target_models'])
        emit('log', '', warning)
        emit('log', '', 'Tác động được tìm thấy trong updater-script: ' + json.dumps(manifest['dangerous'], ensure_ascii=False))
        return p, logs / 'external', manifest
    if mode != 'portkit':
        raise ValueError('Chế độ cài không hợp lệ.')
    emit('phase', '', 'Kiểm ZIP ROM trên PC (đọc khoảng 4,88 GB)')
    stage = logs / 'bootstrap'
    manifest = engine.inspect_package(p, ROM_SHA256, stage)
    runner = '''#!/sbin/sh
set -u
export TMPDIR=/tmp
chmod 755 /tmp/portkit-universal/native-updater
/tmp/portkit-universal/native-updater 3 1 /data/media/0/PortKit_Universal_G965FN_Android16-sign.zip >/tmp/portkit-universal/native-install.log 2>&1
rc=$?
echo "$rc" >/tmp/portkit-universal/native-install.exit
tail -40 /tmp/portkit-universal/native-install.log
exit "$rc"
'''
    runner = runner.replace('/data/media/0/PortKit_Universal_G965FN_Android16-sign.zip', engine.REMOTE_ZIP)
    (stage / 'run-native.sh').write_text(runner, encoding='utf-8', newline='\n')
    emit('log', '', 'ZIP đúng hash và payload contract của bản universal.')
    return p, stage, manifest


def _write_chunk(source, offset, size, destination):
    hasher = hashlib.sha256()
    with Path(source).open('rb') as src, Path(destination).open('wb') as dst:
        src.seek(offset)
        remaining = size
        while remaining:
            block = src.read(min(8 * 1024 * 1024, remaining))
            if not block:
                raise RuntimeError('ZIP ngoài bị thay đổi trong lúc chia chunk.')
            dst.write(block)
            hasher.update(block)
            remaining -= len(block)
    return hasher.hexdigest()


def _wait_external_identity(device, serial, emit, attempts=30, interval=2):
    last_error = 'Recovery chưa trả đủ thuộc tính phần cứng.'
    for attempt in range(attempts):
        try:
            values = device.props()
            model = engine.validate_identity(values)
            return model, values
        except Exception as exc:
            last_error = str(exc)
            if attempt + 1 < attempts:
                emit('log', serial, f'TWRP ADB chưa ổn định; chờ đọc lại thông tin máy ({attempt + 1}/{attempts}).')
                time.sleep(interval)
    raise RuntimeError('Không xác nhận được model/bootloader/revision trong recovery sau nhiều lần thử; chưa chuyển ZIP. Chi tiết: ' + last_error)


def _read_remote_sha256(device, serial, path, emit, *, reconnect_seconds=180, command_timeout=180):
    """Retry only the read-only hash command while recovery ADB reconnects."""
    deadline = time.monotonic() + reconnect_seconds
    attempts = 0
    last_error = 'Recovery chưa trả hash.'
    while time.monotonic() < deadline:
        attempts += 1
        try:
            state = device.run('get-state', timeout=10, check=False)
            if state != 'recovery':
                raise RuntimeError('ADB recovery chưa kết nối.')
            listing = device.run('shell', 'ls', '-l', path,
                                 timeout=min(15, max(5, int(deadline - time.monotonic()))), check=False)
            if not listing.strip():
                state = device.run('get-state', timeout=10, check=False)
                if state == 'recovery':
                    return None
                raise RuntimeError('ADB recovery rớt khi kiểm tra file tạm.')
            output = device.run('shell', 'sha256sum', path,
                                timeout=min(command_timeout, max(5, int(deadline - time.monotonic()))))
            match = re.match(r'^\s*([0-9a-fA-F]{64})(?:\s|$)', output)
            if not match:
                raise RuntimeError('Lệnh kiểm hash không trả SHA-256 hợp lệ.')
            return match.group(1).lower()
        except Exception as exc:
            last_error = str(exc)
            if attempts == 1 or attempts % 5 == 0:
                emit('log', serial, f'Đang chờ ADB recovery phản hồi để đọc hash an toàn ({attempts} lần thử).')
            time.sleep(min(2, max(0, deadline - time.monotonic())))
    raise RuntimeError(f'Không đọc được SHA-256 từ recovery sau {reconnect_seconds}s; dừng trước khi ghép chunk/chạy updater. Chi tiết: {last_error}')


def _push_verified_segment(device, serial, local_path, remote_path, expected_sha, emit):
    """Transfer a small temporary segment; retry only after proving it is absent/bad."""
    last_push_error = ''
    for attempt in range(1, 4):
        try:
            device.run('push', str(local_path), remote_path, timeout=180)
            last_push_error = ''
        except Exception as exc:
            last_push_error = str(exc)
            emit('log', serial, f'ADB mất phản hồi khi gửi đoạn nhỏ; kiểm hash trước khi quyết định gửi lại ({attempt}/3).')
        remote_sha = _read_remote_sha256(device, serial, remote_path, emit,
                                         reconnect_seconds=180, command_timeout=120)
        if remote_sha == expected_sha:
            return
        if attempt == 3:
            detail = 'thiếu trên recovery' if remote_sha is None else 'hash không khớp'
            raise RuntimeError(f'Không truyền được đoạn tạm an toàn sau 3 lần: {detail}.' + (f' Push báo: {last_push_error}' if last_push_error else ''))
        emit('log', serial, 'Chunk tạm thiếu hoặc hash sai; sẽ chỉ gửi lại đúng đoạn tạm, không lặp lệnh ghi ROM.')
        if remote_sha is not None:
            device.run('shell', 'rm', '-f', remote_path, timeout=30)


def _external_storage_mounts(device):
    """Return mounted removable storage paths that survive formatting /data."""
    output = device.run('shell', 'cat', '/proc/mounts', timeout=30)
    candidates = []
    for line in output.splitlines():
        fields = line.split()
        if len(fields) < 3:
            continue
        source, mountpoint, filesystem = fields[:3]
        if filesystem not in EXTERNAL_STORAGE_FILESYSTEMS:
            continue
        if mountpoint == '/external_sd':
            priority = 0
        elif mountpoint == '/usb_otg':
            priority = 1
        elif re.fullmatch(r'/mnt/media_rw/[^/]+', mountpoint):
            priority = 2
        elif re.fullmatch(r'/storage/(?!emulated|self)[^/]+', mountpoint):
            priority = 3
        else:
            continue
        if not re.fullmatch(r'/[A-Za-z0-9_./-]+', mountpoint):
            continue
        candidates.append((priority, mountpoint, filesystem, source))
    return sorted(candidates)


def _remote_file_size(device, path):
    """Read a file's metadata size without scanning multi-gigabyte content."""
    output = device.run('shell', 'ls', '-ln', path, timeout=30)
    match = re.search(r'^\s*\S+\s+\d+\s+\S+\s+\S+\s+(\d+)\s', output, re.M)
    if not match:
        raise RuntimeError('Không đọc được kích thước file recovery từ ls -ln: ' + output.strip())
    return int(match.group(1))


def _can_retry_unica_final_format(rom_sha256, exit_code, log_text):
    """Allow only the exact known UN1CA terminal DATA-unmount failure."""
    return (rom_sha256 == UN1CA_G965F_SHA256 and str(exit_code) != '0' and
            'E9810: could not unmount data aliases' in log_text and
            'script aborted: E9810: Failed to format cache/omr/preload/data.' in log_text)


def _run_unica_final_format(device, manifest, logs, serial, emit):
    helper = Path(manifest['known_unica_format_helper'])
    fs_type = Path(manifest['known_unica_fs_type'])
    remote_dir = '/tmp/exynos9810'
    remote_helper = remote_dir + '/format_partitions.sh'
    remote_fs_type = remote_dir + '/fs_type.prop'
    device.run('shell', 'mkdir', '-p', remote_dir)
    for local_path, remote_path, expected in (
        (helper, remote_helper, UN1CA_FORMAT_HELPER_SHA256),
        (fs_type, remote_fs_type, UN1CA_FS_TYPE_SHA256),
    ):
        if hashlib.sha256(local_path.read_bytes()).hexdigest() != expected:
            raise RuntimeError('Hash helper format UN1CA sai; giữ recovery, không chạy tiếp.')
        device.run('push', str(local_path), remote_path, timeout=60)
        if remote_path == remote_helper:
            device.run('shell', 'chmod', '0755', remote_path)
        remote_hash = device.run('shell', 'sha256sum', remote_path, timeout=30).split()[0].lower()
        if remote_hash != expected:
            raise RuntimeError('Hash helper format trên recovery không khớp; giữ recovery.')
    emit('log', serial, 'Updater chỉ dừng ở bước format DATA cuối; chạy lại helper cùng hash của ZIP sau khi updater đã thoát.')
    output = device.run('shell', '/sbin/sh', remote_helper, 'post_install', timeout=1200)
    data_fs = device.run('shell', 'blkid', '/dev/block/platform/11120000.ufs/by-name/USERDATA', timeout=30)
    if 'TYPE="ext4"' not in data_fs or 'LABEL="data"' not in data_fs:
        raise RuntimeError('Helper đã chạy nhưng chưa xác minh được USERDATA ext4/data: ' + data_fs.strip())
    format_log = logs / 'external-final-format.log'
    device.run('pull', '/tmp/format_data.log', str(format_log), timeout=60, check=False)
    return output, data_fs


def deploy_external_one(rom, adb, serial, logs, emit, manifest):
    """Stage a recovery ZIP as eight ordered chunks, verify it, and run its updater in recovery."""
    device = engine.Device(adb, serial, logs)
    result = {'serial': serial, 'mode': 'external-recovery-zip', 'rom': Path(rom).name,
              'sha256': manifest['sha256'], 'chunk_count': EXTERNAL_CHUNK_COUNT,
              'status': 'FAILED'}
    try:
        state = device.run('get-state')
        values = device.props()
        model = engine.validate_identity(values)
        if model not in manifest['target_models']:
            raise RuntimeError('ROM ngoài không hỗ trợ model thật ' + model)
        result.update(physical_model=model, initial_state=state)
        if state != 'recovery':
            emit('phase', serial, 'Đang vào TWRP')
            device.run('reboot', 'recovery')
            device.wait_state('recovery', 180)
        recovery_model, values = _wait_external_identity(device, serial, emit)
        if recovery_model != model:
            raise RuntimeError('Model phần cứng đổi sau khi vào recovery.')
        needs_external_storage = bool(manifest.get('dangerous', {}).get('format_userdata') or
                                      manifest.get('dangerous', {}).get('repartition'))
        mounts = _external_storage_mounts(device) if needs_external_storage else []
        known_unica_internal_safe = False
        if needs_external_storage and not mounts and manifest.get('sha256') == UN1CA_G965F_SHA256:
            preflight = Path(manifest['known_unica_preflight'])
            remote_preflight = '/tmp/portkit-unica-preflight.sh'
            device.run('push', str(preflight), remote_preflight, timeout=60)
            device.run('shell', 'chmod', '0755', remote_preflight)
            try:
                preflight_output = device.run('shell', '/sbin/sh', remote_preflight, 'star2lte', timeout=60)
                known_unica_internal_safe = True
                emit('log', serial, 'UN1CA geometry preflight PASS; layout đã đủ nên ZIP có thể ở /data mà không bị bước repartition xóa giữa chừng.')
                emit('log', serial, preflight_output.strip())
            except Exception as exc:
                raise RuntimeError('Layout hiện tại không qua preflight UN1CA. ZIP không được đặt trong USERDATA vì ROM sẽ repartition; cần microSD/USB-OTG đã mount rồi chạy lại. ' + str(exc)) from exc
        if needs_external_storage and mounts:
            _, storage_mount, storage_fs, storage_source = mounts[0]
            if manifest['size'] > 4 * 1024 * 1024 * 1024 and storage_fs == 'vfat':
                raise RuntimeError('ZIP lớn hơn 4 GiB nhưng storage ngoài là FAT32/vfat. Dùng exFAT hoặc ext4.')
            storage_root = storage_mount + '/PortKit-External'
            emit('log', serial, f'ROM sẽ format DATA; staging trên {storage_mount} ({storage_fs}, {storage_source}).')
        else:
            storage_mount = '/data/media/0'
            storage_root = EXTERNAL_REMOTE
            if needs_external_storage and not known_unica_internal_safe:
                raise RuntimeError('ROM ngoài format/repartition DATA. Gắn microSD hoặc USB-OTG exFAT/ext4 với ít nhất 7 GB trống, mount trong TWRP rồi chạy lại; không thể đặt ZIP này trong /data/media/0.')
        device.run('shell', 'mkdir', '-p', storage_root)
        free_output = device.run('shell', 'df', '-Pk', storage_mount)
        rows = [line.split() for line in free_output.splitlines() if line.strip()]
        if not rows or len(rows[-1]) < 4 or not rows[-1][3].isdigit():
            raise RuntimeError('Không xác định được dung lượng trống trên storage staging ' + storage_mount + '.')
        free_bytes = int(rows[-1][3]) * 1024
        chunk_bytes = math.ceil(manifest['size'] / EXTERNAL_CHUNK_COUNT)
        required_bytes = manifest['size'] + chunk_bytes + 256 * 1024 * 1024
        if free_bytes < required_bytes:
            raise RuntimeError(f'Không đủ dung lượng trên {storage_mount}: cần khoảng {required_bytes:,} byte trong lúc ghép chunk, còn {free_bytes:,}.')
        result['staging_root'] = storage_root
        remote_zip = storage_root + '/external-rom.zip'
        device.run('shell', 'rm', '-f', remote_zip)
        chunk_path = logs / 'external-chunk.tmp'
        segment_path = logs / 'external-segment.tmp'
        part_path = storage_root + '/part.bin'
        segment_remote = storage_root + '/segment.bin'
        base, remainder = divmod(manifest['size'], EXTERNAL_CHUNK_COUNT)
        offset = 0
        for index in range(EXTERNAL_CHUNK_COUNT):
            size = base + (1 if index < remainder else 0)
            chunk_sha = _write_chunk(rom, offset, size, chunk_path)
            emit('phase', serial, f'Đang chuyển ROM ngoài: phần {index + 1}/{EXTERNAL_CHUNK_COUNT}')
            device.run('shell', 'rm', '-f', part_path)
            device.run('shell', 'touch', part_path)
            segment_offset = 0
            while segment_offset < size:
                segment_size = min(EXTERNAL_TRANSFER_CHUNK_BYTES, size - segment_offset)
                segment_sha = _write_chunk(chunk_path, segment_offset, segment_size, segment_path)
                _push_verified_segment(device, serial, segment_path, segment_remote, segment_sha, emit)
                device.run('shell', "cat '" + segment_remote + "' >> '" + part_path + "' && rm -f '" + segment_remote + "'", timeout=120)
                segment_offset += segment_size
                emit('log', serial, f'Đã truyền đoạn nhỏ {segment_offset:,}/{size:,} byte của phần {index + 1}/{EXTERNAL_CHUNK_COUNT}.')
            remote_chunk_sha = _read_remote_sha256(device, serial, part_path, emit,
                                                   reconnect_seconds=180, command_timeout=180)
            if remote_chunk_sha != chunk_sha:
                raise RuntimeError(f'Hash phần {index + 1}/{EXTERNAL_CHUNK_COUNT} không khớp; dừng trước khi ghép hoặc chạy updater.')
            device.run('shell', "cat '" + part_path + "' >> '" + remote_zip + "' && rm -f '" + part_path + "' && sync", timeout=300)
            offset += size
            chunk_path.unlink(missing_ok=True)
            segment_path.unlink(missing_ok=True)
            remote_size = _remote_file_size(device, remote_zip)
            if remote_size != offset:
                raise RuntimeError(f'Kích thước ROM sai sau phần {index + 1}/{EXTERNAL_CHUNK_COUNT}.')
            emit('log', serial, f'Đã ghép phần {index + 1}/{EXTERNAL_CHUNK_COUNT} ({offset:,}/{manifest["size"]:,} byte).')
        remote_hash = _read_remote_sha256(device, serial, remote_zip, emit,
                                           reconnect_seconds=1200, command_timeout=900)
        if remote_hash != manifest['sha256']:
            raise RuntimeError('SHA-256 ZIP sau khi ghép trên thiết bị không khớp.')
        updater = '/tmp/portkit-external-update-binary'
        remote_runner = '/tmp/portkit-external-run-update.sh'
        device.run('push', str(manifest['update_binary']), updater, timeout=120)
        device.run('shell', 'chmod', '0755', updater)
        runner = f'''#!/sbin/sh
set +e
"/tmp/portkit-external-update-binary" 3 1 "{remote_zip}" > "/tmp/portkit-external-install.log" 2>&1
rc=$?
echo "$rc" > "/tmp/portkit-external-install.exit"
sync
tail -80 "/tmp/portkit-external-install.log"
exit 0
'''
        local_runner = logs / 'external-run-update.sh'
        local_runner.write_text(runner, encoding='utf-8', newline='\n')
        device.run('push', str(local_runner), remote_runner, timeout=60)
        device.run('shell', 'chmod', '0755', remote_runner)
        emit('phase', serial, 'Đang chạy updater của ROM ngoài — không rút cáp hoặc tắt máy')
        runner_error = None
        try:
            device.run('shell', '/sbin/sh', remote_runner, timeout=7200)
        except Exception as exc:
            runner_error = str(exc)
            emit('log', serial, 'ADB shell kết thúc bất thường; đang đọc mã updater từ recovery, không retry updater.')
        device.run('pull', '/tmp/portkit-external-install.log', str(device.out / 'external-install.log'), timeout=120, check=False)
        try:
            exit_code = device.run('shell', 'cat', '/tmp/portkit-external-install.exit', timeout=30).strip()
        except Exception as exc:
            detail = ('; ADB shell: ' + runner_error) if runner_error else ''
            raise RuntimeError('Không đọc được mã thoát của updater; giữ recovery và không retry.' + detail) from exc
        result['updater_exit_code'] = exit_code
        if exit_code != '0':
            detail = ('; ADB shell: ' + runner_error) if runner_error else ''
            log_path = device.out / 'external-install.log'
            log_tail = ''
            log_text = ''
            if log_path.is_file():
                log_text = log_path.read_text(encoding='utf-8', errors='replace').replace('\x00', '')
                log_tail = '\n'.join(log_text.splitlines()[-20:])
            if _can_retry_unica_final_format(manifest['sha256'], exit_code, log_text):
                _run_unica_final_format(device, manifest, logs, serial, emit)
                result['post_install_recovered'] = True
                result['status'] = 'EXTERNAL_INSTALL_RECOVERED_REBOOT_MANUALLY'
                result['note'] = 'UN1CA đã ghi image; helper format cuối được xác minh theo hash và chạy lại sau khi updater thoát. USERDATA đã format; reboot thủ công trong TWRP.'
                device.run('shell', 'rm', '-f', remote_zip, check=False)
                emit('result', serial, result)
                return result
            raise RuntimeError('Updater ROM ngoài trả mã lỗi ' + exit_code + '; xem external-install.log. Không tự retry.' + detail +
                               (('\nCuối log:\n' + log_tail) if log_tail else ''))
        device.run('shell', 'rm', '-f', remote_zip, check=False)
        result['status'] = 'EXTERNAL_INSTALL_PASS_REBOOT_MANUALLY'
        result['note'] = 'ROM ngoài tự quản lý wipe/repartition. Chưa tự reboot hoặc xác nhận boot; xem log rồi reboot thủ công trong recovery.'
        emit('result', serial, result)
        return result
    except Exception as exc:
        result['error'] = str(exc)
        result['status'] = 'FAILED'
        try:
            device.run('pull', '/tmp/portkit-external-install.log', str(device.out / 'external-install.log'), timeout=30, check=False)
        except Exception:
            pass
        emit('result', serial, result)
        return result


def operate(rom, adb, selected, action, allow_layout, logs, emit, confirmed=False, mode='portkit'):
    if action not in ('package', 'inventory', 'flash', 'check-boot', 'verify-reboot'):
        raise ValueError('Thao tác không hợp lệ.')
    if action == 'flash' and not confirmed:
        raise ValueError('Chưa xác nhận xóa dữ liệu các máy đã chọn.')
    if mode == 'external' and action not in ('package', 'flash'):
        raise ValueError('Chế độ ROM ngoài chỉ hỗ trợ kiểm ZIP hoặc cài recovery ZIP.')
    if action != 'package' and (not selected or len(set(selected)) != len(selected)):
        raise ValueError('Chọn máy cụ thể trước khi chạy.')
    if not _operation_lock.acquire(blocking=False):
        raise RuntimeError('Một thao tác khác đang chạy.')
    base_device = engine.Device
    try:
        rom, stage, manifest = prepare_package(rom, logs, emit, mode=mode)
        if action == 'package':
            return []
        # Re-read connected identities AFTER package validation and BEFORE any wipe.
        validate_selection(scan(adb), selected,
                           allowed_models=manifest.get('target_models') if mode == 'external' else None)
        if mode == 'external':
            results = []
            for index, serial in enumerate(selected, 1):
                emit('log', serial, f'Bắt đầu cài ROM ngoài trên máy {index}/{len(selected)}.')
                result = deploy_external_one(rom, adb, serial, logs, emit, manifest)
                results.append(result)
                (logs / 'batch-result.json').write_text(json.dumps(results, indent=2), encoding='utf-8')
                if result['status'] == 'FAILED':
                    emit('log', serial, 'Dừng batch; không tự retry hoặc chuyển sang máy tiếp theo.')
                    break
            return results
        helper = app_dir() / 'bootstrap' / 'sgdisk-static'
        if action == 'flash' and allow_layout:
            if not helper.is_file() or engine.digest(helper) != HELPER_SHA256:
                raise ValueError('Thiếu helper layout đúng hash trong bộ công cụ.')

        class ProgressDevice(base_device):
            def run(self, *args, **kwargs):
                phase = phase_for(args)
                if phase:
                    emit('phase', self.serial, phase)
                return super().run(*args, **kwargs)

        engine.Device = ProgressDevice
        args = SimpleNamespace(adb=str(adb), logs=logs, zip=rom,
                               expected_sha256=ROM_SHA256, flash=action == 'flash',
                               fresh=action == 'flash', verify_reboot=action == 'verify-reboot',
                               check_boot=action == 'check-boot', prepare_layout=allow_layout,
                               layout_helper=helper, use_prepared_data=False,
                               no_reboot=False, boot_timeout=600)
        results = []
        for index, serial in enumerate(selected, 1):
            emit('log', serial, f'Bắt đầu máy {index}/{len(selected)}: {action}.')
            result = engine.deploy_one(args, serial, stage, manifest)
            results.append(result)
            emit('result', serial, result)
            (logs / 'batch-result.json').write_text(json.dumps(results, indent=2), encoding='utf-8')
            if result['status'] == 'FAILED':
                # Stop the batch; don't wipe the next phone after an unexpected failure.
                emit('log', serial, 'Dừng batch. Không tự retry flash hoặc cài các máy còn lại.')
                break
        return results
    finally:
        engine.Device = base_device
        _operation_lock.release()


STATUS_TEXT = {
    'EXTERNAL_INSTALL_PASS_REBOOT_MANUALLY': 'Updater ROM ngoài xong — xem log rồi reboot recovery thủ công',
    'SETUP_REQUIRED': 'Đã boot — hoàn tất Setup Wizard',
    'BOOT_CHECK_PASS': 'Kiểm boot đạt',
    'BOOT_AND_SETTINGS_REBOOT_PASS': 'Cài và reboot đạt',
    'BOOT_SETTINGS_OWNED_TEE_KEY_REBOOT_PASS': 'Reboot + khóa TEE đạt',
    'RECOVERY_INVENTORY_PASS': 'Đã kiểm layout trong TWRP',
    'INVENTORY_PASS_RECOVERY_REQUIRED_FOR_GEOMETRY': 'Cần TWRP để kiểm layout',
    'FAILED': 'Lỗi — xem log',
}
