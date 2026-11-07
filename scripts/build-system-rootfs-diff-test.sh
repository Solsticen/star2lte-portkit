#!/usr/bin/env bash
set -euo pipefail

# Build a tiny diagnostic OTA which applies only blocks changed by replacing
# the Android 16 root skeleton with the known-good Duhan rootfs skeleton.

KIT_ROOT="$(cd "$(dirname "$0")/.." && pwd)"
SOURCE_RAW="${1:?usage: $0 source.raw target.raw output.zip}"
TARGET_RAW="${2:?usage: $0 source.raw target.raw output.zip}"
OUTPUT="${3:?usage: $0 source.raw target.raw output.zip}"
TOOLS="${PORTKIT_UN1CA_OUT:-$KIT_ROOT/workspace/un1ca/out/tools/bin}"
UPDATER="${PORTKIT_UPDATER_BINARY:-$KIT_ROOT/workspace/un1ca/prebuilts/bootable/deprecated-ota/updater}"

[ -f "$SOURCE_RAW" ] && [ -f "$TARGET_RAW" ] || { echo "raw SYSTEM images are missing" >&2; exit 1; }
[ -x "$UPDATER" ] || { echo "recovery updater binary is missing: $UPDATER" >&2; exit 1; }

WORK="$(mktemp -d "${TMPDIR:-/tmp}/system-rootfs-diff.XXXXXX")"
trap 'rm -rf "$WORK"' EXIT
python3 - "$SOURCE_RAW" "$TARGET_RAW" "$WORK/system.new.dat" "$WORK/system.transfer.list" <<'PY'
import os, sys
src, tgt, out, transfer = sys.argv[1:]
block = 4096
size = os.path.getsize(src)
if size != os.path.getsize(tgt) or size % block:
    raise SystemExit("source and target images do not have identical geometry")
ranges = []
start = None
with open(src, "rb", buffering=16 * 1024 * 1024) as fs, \
        open(tgt, "rb", buffering=16 * 1024 * 1024) as ft, \
        open(out, "wb", buffering=16 * 1024 * 1024) as fo:
    index = 0
    while True:
        old = fs.read(16 * 1024 * 1024)
        new = ft.read(16 * 1024 * 1024)
        if not old:
            break
        if len(old) != len(new):
            raise SystemExit("short target image")
        for offset in range(0, len(old), block):
            if old[offset:offset + block] != new[offset:offset + block]:
                if start is None:
                    start = index
                fo.write(new[offset:offset + block])
            elif start is not None:
                ranges.append((start, index))
                start = None
            index += 1
    if start is not None:
        ranges.append((start, index))
with open(transfer, "w", encoding="ascii") as stream:
    stream.write("4\n%d\n0\n0\n" % (size // block))
    for first, last in ranges:
        stream.write("new 2,%d,%d\n" % (first, last))
changed = sum(last - first for first, last in ranges)
print(f"changed blocks: {changed} ({changed * block} bytes), ranges: {len(ranges)}")
PY
brotli --quality=6 --output="$WORK/system.new.dat.br" "$WORK/system.new.dat"
rm -f "$WORK/system.new.dat"

mkdir -p "$WORK/META-INF/com/google/android"
cp -a "$UPDATER" "$WORK/META-INF/com/google/android/update-binary"
cat > "$WORK/META-INF/com/google/android/updater-script" <<'EDIFY'
ui_print("Applying Duhan rootfs compatibility diagnostic");
block_image_update("/dev/block/platform/11120000.ufs/by-name/SYSTEM",
    package_extract_file("system.transfer.list"),
    "system.new.dat.br", "system.patch.dat") ||
    abort("E9810: rootfs compatibility patch failed");
ui_print("Rootfs compatibility blocks written; reboot to test");
EDIFY
: > "$WORK/system.patch.dat"
mkdir -p "$(dirname "$OUTPUT")"
UNSIGNED="$WORK/unsigned.zip"
(
    cd "$WORK"
    zip -q -X "$UNSIGNED" META-INF/com/google/android/update-binary META-INF/com/google/android/updater-script system.transfer.list system.new.dat.br system.patch.dat
)
SIGNAPK="${SIGNAPK:-$KIT_ROOT/workspace/un1ca/out/tools/bin/signapk}"
CERT="${PORTKIT_OTA_CERT:-$KIT_ROOT/private/ota/portkit_ota.x509.pem}"
KEY="${PORTKIT_OTA_KEY:-$KIT_ROOT/private/ota/portkit_ota.pk8}"
"$SIGNAPK" -w "$CERT" "$KEY" "$UNSIGNED" "$OUTPUT"
sha256sum "$OUTPUT"
