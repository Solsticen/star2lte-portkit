SKIPUNZIP=1
[ "$TARGET_CODENAME" = star2lte ] || return 0
[ "${PORTKIT_TRUST_PROFILE:-false}" = true ] || return 0
type _EXYNOS9810_FINAL_SET_METADATA >/dev/null 2>&1 || return 1
python3 - "$WORK_DIR/system/system/build.prop" <<'PY' || return 1
from pathlib import Path
import re, sys
p = Path(sys.argv[1])
s = p.read_text()
s, n = re.subn(r'^ro\.security\.knoxmatrix=(?:true|false)$', 'ro.security.knoxmatrix=false', s, flags=re.M)
assert n == 1, 'Expected exactly one Knox Matrix capability property'
p.write_text(s)
PY
_EXYNOS9810_FINAL_SET_METADATA system system/system/build.prop 0 0 644 u:object_r:system_file:s0 || return 1
LOG '- Disabled unsupported donor Knox Matrix capability metadata on S9+'
