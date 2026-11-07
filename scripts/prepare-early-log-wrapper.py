from pathlib import Path
import hashlib

base = Path(__file__).resolve().parents[2]
raw = (base / 'outputs/debug-20261004/portkit-boot-log-wrapper').read_bytes()
assert hashlib.sha256(raw).hexdigest() == 'a7b95733db6dc950ec05d8b0de08100ce870bdadcdb57aaeb5145c7bc2234edb'
before = b'/data/local/tmp/portkit-bootlog-launch.txt\0'
after = b'/data/local/tmp/portkit-early-launch.txt\0'
assert raw.count(before) == 1 and len(after) < len(before)
raw = raw.replace(before, after.ljust(len(before), b'\0'))
(base / 'outputs/debug-20261004/portkit-early-log-wrapper').write_bytes(raw)
print(hashlib.sha256(raw).hexdigest())
