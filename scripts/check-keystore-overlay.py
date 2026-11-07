#!/usr/bin/env python3
"""Exercise build overlay on a copy and check all other smali stays identical."""
from pathlib import Path
import re
import subprocess

kit = Path('/home/mkla1111/s9-port-build/port-kit')
root = kit / 'workspace/un1ca'
mod = kit / 'overlay/unica/mods/zzzzzzzzzzz_keystore_protection'
base = root / 'out/target/star2lte/apktool/system/framework/services.jar/smali/com/android/server/locksettings/SyntheticPasswordManager.smali'
testroot = kit / 'inspect/keystore-overlay-check'
relative = Path('system/framework/services.jar/smali/com/android/server/locksettings/SyntheticPasswordManager.smali')
file = testroot / relative
file.parent.mkdir(parents=True, exist_ok=True)
before = base.read_text()
file.write_text(before)
upstream = (root / 'unica/patches/exynos9810_device_stack/customize.sh').read_text()
helper = re.search(r'(?ms)^_EXYNOS9810_REPLACE_SMALI_METHOD\(\)\n\{.*?(?=^_EXYNOS9810_PATCH_SERVICES_SP_SOFTWARE_CRYPTO\(\))', upstream)
assert helper
helperfile = testroot / 'method-helper.sh'
helperfile.write_text(helper[0])
script = f'''set -euo pipefail
source '{helperfile}'
LOG() {{ printf '%s\\n' "$*"; }}
LOGE() {{ printf '%s\\n' "$*" >&2; }}
DECODE_APK() {{ test "$1" = system && test "$2" = system/framework/services.jar; }}
TARGET_CODENAME=star2lte
PORTKIT_TRUST_PROFILE=true
APKTOOL_DIR='{testroot}'
MODPATH='{mod}'
source "$MODPATH/customize.sh"
'''
subprocess.run(['bash', '-c', script], check=True)
after = file.read_text()
for name in ['createSpBlob', 'decryptSpBlob']:
    pattern = r'^\.method[^\n]* ' + name + r'\([^\n]*\n(.*?)^\.end method'
    body = re.findall(pattern, after, re.M | re.S)
    assert len(body) == 1
    assert body[0].rstrip('\n') == (mod / (name + '.smali-body')).read_text().rstrip('\n')
    before = re.sub(pattern, '', before, flags=re.M | re.S)
    after = re.sub(pattern, '', after, flags=re.M | re.S)
assert before == after, 'Unrelated smali changed'
print('Keystore overlay dry check passed; only two donor methods restored.')
