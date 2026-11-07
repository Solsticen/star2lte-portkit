#!/usr/bin/env bash
set -euo pipefail
KIT=/home/mkla1111/s9-port-build/port-kit
SOURCE="$KIT/workspace/un1ca/out/UN1CA_3.2.0-null_25691001_star2lte-sign.zip"
WORK=$(mktemp -d /tmp/verify-vendor-diagnostic.XXXXXX)
trap 'rm -rf "$WORK"' EXIT
unzip -p "$SOURCE" vendor.transfer.list > "$WORK/vendor.transfer.list"
unzip -p "$SOURCE" vendor.new.dat.br > "$WORK/vendor.new.dat.br"
brotli -d -o "$WORK/vendor.new.dat" "$WORK/vendor.new.dat.br"
python3 - "$WORK" <<'PY'
from pathlib import Path
import sys
root = Path(sys.argv[1])
lines = (root / 'vendor.transfer.list').read_text().splitlines()[4:]
with (root / 'vendor.img').open('w+b') as out, (root / 'vendor.new.dat').open('rb') as stream:
    out.truncate(1363148800)
    for line in lines:
        cmd, text = line.split()
        numbers = [int(n) for n in text.split(',')][1:]
        if cmd != 'new':
            assert cmd in ('zero', 'erase')
            continue
        for first, last in zip(numbers[::2], numbers[1::2]):
            out.seek(first * 4096)
            remain = (last - first) * 4096
            while remain:
                value = stream.read(min(remain, 16 * 1024 * 1024))
                assert value, 'Truncated new.dat'
                out.write(value)
                remain -= len(value)
    assert not stream.read(1), 'Unconsumed new.dat bytes'
PY
debugfs -R 'cat /etc/selinux/vendor_sepolicy.cil' "$WORK/vendor.img" > "$WORK/vendor_sepolicy.cil" 2> "$WORK/debugfs.log"
debugfs -R 'cat /etc/selinux/plat_sepolicy_vers.txt' "$WORK/vendor.img" > "$WORK/plat_sepolicy_vers.txt" 2>> "$WORK/debugfs.log"
test "$(tr -d '\r\n' < "$WORK/plat_sepolicy_vers.txt")" = 33.0
EXPECTED=e88193da6b16dc55a4a2e4e10d2cfb61ba42a27686a53018891b3ac7bddec94a
ACTUAL=$(sha256sum "$WORK/vendor_sepolicy.cil" | cut -d ' ' -f 1)
[ "$ACTUAL" = "$EXPECTED" ] || { cat "$WORK/debugfs.log"; echo 'VENDOR payload differs from tested policy' >&2; exit 1; }
echo "VENDOR image policy matches on-device compiler probe: $ACTUAL"
cp "$WORK/vendor_sepolicy.cil" "$KIT/inspect/vendor33-image-policy.cil"
cp "$WORK/plat_sepolicy_vers.txt" "$KIT/inspect/vendor33-image-policy-version.txt"
