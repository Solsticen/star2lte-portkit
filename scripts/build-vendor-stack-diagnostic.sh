#!/usr/bin/env bash
set -euo pipefail
KIT=/home/mkla1111/s9-port-build/port-kit
SOURCE="$KIT/workspace/un1ca/out/UN1CA_3.2.0-null_25691001_star2lte-sign.zip"
OUT="$KIT/artifacts/UN1CA-vendor33-odm-diagnostic-sign.zip"
WORK=$(mktemp -d /tmp/vendor-stack-diagnostic.XXXXXX)
trap 'rm -rf "$WORK"' EXIT
mkdir -p "$WORK/META-INF/com/google/android" "$WORK/diagnostic"
python3 - "$SOURCE" "$WORK" <<'PY'
import sys, zipfile
from pathlib import Path
source, work = Path(sys.argv[1]), Path(sys.argv[2])
limits = {'vendor': 1363148800 // 4096, 'odm': 734003200 // 4096}
with zipfile.ZipFile(source) as archive:
    for part, limit in limits.items():
        transfer = archive.read(part + '.transfer.list').decode('ascii')
        lines = transfer.splitlines()
        assert int(lines[1]) <= limit, (part, 'image too large')
        for line in lines[4:]:
            words = line.split()
            assert words[0] in ('new', 'zero', 'erase'), (part, 'incremental command', line)
            values = [int(v) for v in words[1].split(',')]
            assert values[0] == len(values) - 1 and values[0] % 2 == 0
            assert all(0 <= v <= limit for v in values[1:])
        for suffix in ('.transfer.list', '.new.dat.br', '.patch.dat'):
            name = part + suffix
            with archive.open(name) as src, (work / name).open('wb') as dst:
                import shutil
                shutil.copyfileobj(src, dst)
        print(part, 'blocks', lines[1], 'compressed_bytes', (work / (part + '.new.dat.br')).stat().st_size)
    with archive.open('META-INF/com/google/android/update-binary') as src, (work / 'META-INF/com/google/android/update-binary').open('wb') as dst:
        import shutil
        shutil.copyfileobj(src, dst)
PY
chmod 0755 "$WORK/META-INF/com/google/android/update-binary"
cat > "$WORK/diagnostic/backup.sh" <<'SH'
#!/sbin/sh
set -eu
BASE=/dev/block/platform/11120000.ufs/by-name
OUT=/sdcard/portkit-before-vendor33
mkdir -p "$OUT"
for part in VENDOR ODM; do
    block="$BASE/$part"
    case "$part" in VENDOR) expected=1363148800;; ODM) expected=734003200;; esac
    [ "$(blockdev --getsize64 "$block")" = "$expected" ] || exit 1
    file="$OUT/$part.img"
    if [ ! -f "$file" ]; then
        dd if="$block" of="$file" bs=1048576 || exit 1
        sync
    fi
    [ "$(wc -c < "$file")" = "$expected" ] || { echo "Incomplete $part backup"; exit 1; }
    sha256sum "$file" > "$OUT/$part.img.sha256"
    cat "$OUT/$part.img.sha256"
done
echo 'VENDOR and ODM backups verified for size and saved with hashes'
SH
chmod 0755 "$WORK/diagnostic/backup.sh"
cat > "$WORK/META-INF/com/google/android/updater-script" <<'EDIFY'
ui_print("Repair VENDOR/ODM to match Android16 build; back up both first");
assert(getprop("ro.product.device") == "star2lte");
package_extract_file("diagnostic/backup.sh", "/tmp/portkit-vendor-backup.sh");
run_program("/sbin/sh", "/tmp/portkit-vendor-backup.sh") == 0 || abort("EV33: backup failed; partitions not written");
ui_print("Backups stored in /sdcard/portkit-before-vendor33");
block_image_update("/dev/block/platform/11120000.ufs/by-name/VENDOR", package_extract_file("vendor.transfer.list"), "vendor.new.dat.br", "vendor.patch.dat") || abort("EV33: VENDOR update failed");
block_image_update("/dev/block/platform/11120000.ufs/by-name/ODM", package_extract_file("odm.transfer.list"), "odm.new.dat.br", "odm.patch.dat") || abort("EV33: ODM update failed");
ui_print("VENDOR/ODM updated; SYSTEM and BOOT retained");
EDIFY
(cd "$WORK" && zip -q -0 -X "$WORK/unsigned.zip" META-INF/com/google/android/update-binary META-INF/com/google/android/updater-script diagnostic/backup.sh vendor.transfer.list vendor.new.dat.br vendor.patch.dat odm.transfer.list odm.new.dat.br odm.patch.dat)
"$KIT/workspace/un1ca/out/tools/bin/signapk" -w "$KIT/private/ota/portkit_ota.x509.pem" "$KIT/private/ota/portkit_ota.pk8" "$WORK/unsigned.zip" "$OUT"
sha256sum "$OUT"
unzip -tq "$OUT"
ls -lh "$OUT"
