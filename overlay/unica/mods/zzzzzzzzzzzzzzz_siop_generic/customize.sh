SKIPUNZIP=1
[ "$TARGET_CODENAME" = star2lte ] || return 0
[ "${PORTKIT_TRUST_PROFILE:-false}" = true ] || return 0
type _EXYNOS9810_FINAL_SET_METADATA >/dev/null 2>&1 || return 1
# Select the Samsung app's generic profile for the actual Exynos9810 hardware.
# Preserve SDHMS code, signature, thermal HAL and protection controls.
python3 - "$WORK_DIR/system/system/etc/floating_feature.xml" <<'PY' || return 1
from pathlib import Path
import re, sys
p = Path(sys.argv[1])
data = p.read_bytes()
tag = b'SEC_FLOATING_FEATURE_SYSTEM_CONFIG_SIOP_POLICY_FILENAME'
pattern = rb'(<'+tag+rb'>)([^<]*)(</'+tag+rb'>)'
matches = list(re.finditer(pattern, data))
assert len(matches) == 1, 'Expected exactly one SIOP policy selector'
assert matches[0].group(2) in (b'ssrm_default', b'siop_default'), 'Unexpected SIOP profile'
updated, count = re.subn(pattern, lambda m: m.group(1)+b'siop_default'+m.group(3), data)
assert count == 1
if updated != data:
    p.write_bytes(updated)
PY
_EXYNOS9810_FINAL_SET_METADATA system system/system/etc/floating_feature.xml 0 0 644 u:object_r:system_file:s0 || return 1
LOG '- Selected genuine generic SIOP profile for Exynos9810'
