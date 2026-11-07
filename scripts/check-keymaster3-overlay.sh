#!/usr/bin/env bash
set -euo pipefail
KIT=/home/mkla1111/s9-port-build/port-kit
SRC_DIR=$KIT/workspace/un1ca
WORK_DIR=$KIT/inspect/keymaster3-overlay-check/work_dir
MODPATH=$KIT/overlay/unica/mods/zzzzzzzzzzzz_keymaster3
TARGET_CODENAME=star2lte
PORTKIT_TRUST_PROFILE=true
mkdir -p "$WORK_DIR/vendor/etc/vintf" "$WORK_DIR/vendor/etc/init" "$WORK_DIR/configs"
cp "$KIT/inspect/manifest-before-keymaster3.xml" "$WORK_DIR/vendor/etc/vintf/manifest.xml"
: > "$WORK_DIR/configs/metadata-check.txt"
_EXYNOS9810_FINAL_SET_METADATA() {
    printf '%s %s %s %s %s %s\n' "$@" >> "$WORK_DIR/configs/metadata-check.txt"
}
LOG() { printf '%s\n' "$*"; }
LOGE() { printf '%s\n' "$*" >&2; }
bash -n "$MODPATH/customize.sh"
source "$MODPATH/customize.sh"
grep -q 'vendor vendor/bin/hw/android.hardware.keymaster@3.0-service 0 2000 755 u:object_r:hal_keymaster_default_exec:s0' "$WORK_DIR/configs/metadata-check.txt"
grep -q 'vendor vendor/etc/init/android.hardware.keymaster@3.0-service.rc 0 0 644 u:object_r:vendor_configs_file:s0' "$WORK_DIR/configs/metadata-check.txt"
! grep -q 'stdio_to_kmsg\|/efs\|LD_LIBRARY_PATH' "$WORK_DIR/vendor/etc/init/android.hardware.keymaster@3.0-service.rc"
python3 - "$KIT/inspect/keymaster3-runpath-manifest.json" "$WORK_DIR/vendor" <<'PY'
import hashlib
import json
from pathlib import Path
import subprocess
import sys
records = json.loads(Path(sys.argv[1]).read_text())
for rel, record in records.items():
    path = Path(sys.argv[2]) / rel
    assert hashlib.sha256(path.read_bytes()).hexdigest() == record['sha256'], rel
    assert subprocess.check_output(['patchelf', '--print-rpath', str(path)], text=True).strip() == record['runpath'], rel
    assert sorted(subprocess.check_output(['patchelf', '--print-needed', str(path)], text=True).splitlines()) == record['needed'], rel
print('13 private KM3 ELF hashes, RUNPATH and original DT_NEEDED verified')
PY
python3 - "$WORK_DIR/vendor/etc/vintf/manifest.xml" <<'PY'
import sys
import xml.etree.ElementTree as ET
tree = ET.parse(sys.argv[1])
blocks = [h for h in tree.getroot().findall('hal') if h.findtext('name') == 'android.hardware.keymaster']
assert len(blocks) == 1
hal = blocks[0]
assert sorted(v.text for v in hal.findall('version')) == ['3.0', '4.0']
assert sorted(v.text for v in hal.findall('fqname')) == ['@3.0::IKeymasterDevice/default', '@4.0::IKeymasterDevice/default']
PY
echo 'Keymaster3 overlay source hashes, staging, XML and requested metadata passed'
