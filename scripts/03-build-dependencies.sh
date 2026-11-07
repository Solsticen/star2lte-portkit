#!/usr/bin/env bash
set -euo pipefail
# shellcheck disable=SC1091
source "$(dirname "$0")/lib.sh"
require_linux
require_java21
load_buildenv

# Samloader and its build backend are installed from the locked Linux wheels.
export PIP_NO_INDEX=1
export PIP_FIND_LINKS="$KIT_ROOT/cache/pip"

# Apktool and signapk resolve only from the locked Gradle distributions and
# dependency cache. The source patch also adds --offline to both builds.
export GRADLE_USER_HOME="$KIT_ROOT/workspace/gradle-home"
GRADLE_CACHE_ARCHIVE="$KIT_ROOT/cache/gradle/gradle-modules-apktool-signapk-20260929.tar.gz"
GRADLE_CACHE_MARKER="$GRADLE_USER_HOME/.portkit-gradle-cache"
GRADLE_CACHE_SHA256="37ca16d449fb18ff67cc7e14c43675bbeffb26f43a1730845951272470723091"
mkdir -p "$GRADLE_USER_HOME"
if [ ! -f "$GRADLE_CACHE_MARKER" ] || [ "$(cat "$GRADLE_CACHE_MARKER")" != "$GRADLE_CACHE_SHA256" ]; then
    rm -rf "$GRADLE_USER_HOME/caches/modules-2"
    tar -xzf "$GRADLE_CACHE_ARCHIVE" -C "$GRADLE_USER_HOME"
    printf '%s\n' "$GRADLE_CACHE_SHA256" > "$GRADLE_CACHE_MARKER"
fi

"$PYTHON_BIN" - "$KIT_ROOT" "$SOURCE_DIR" <<'PY'
import json
import re
import subprocess
import sys
from pathlib import Path

kit = Path(sys.argv[1]).resolve()
source = Path(sys.argv[2]).resolve()
manifest = json.loads((kit / "manifests/source-lock.json").read_text(encoding="utf-8"))
for item in manifest["gradle"]["distributions"]:
    properties = source / item["project"] / "gradle/wrapper/gradle-wrapper.properties"
    if not properties.is_file():
        raise SystemExit(f"missing Gradle wrapper properties: {properties}")
    uri = (kit / item["path"]).resolve().as_uri().replace(":", r"\:", 1)
    text = properties.read_text(encoding="utf-8")
    updated, count = re.subn(r"(?m)^distributionUrl=.*$", f"distributionUrl={uri}", text, count=1)
    if count != 1:
        raise SystemExit(f"cannot lock Gradle distribution URL: {properties}")
    properties.write_text(updated, encoding="utf-8")
    project = source / item["project"]
    relative = properties.relative_to(project)
    subprocess.run(["git", "-C", str(project), "add", str(relative)], check=True)
    staged = subprocess.run(
        ["git", "-C", str(project), "diff", "--cached", "--quiet"],
        check=False,
    )
    if staged.returncode not in (0, 1):
        raise SystemExit(f"cannot inspect staged Gradle wrapper change: {project}")
    if staged.returncode == 1:
        subprocess.run(
            ["git", "-C", str(project), "commit", "--amend", "--no-edit", "--quiet"],
            check=True,
        )
PY

APKSIG_JAR="$(find "$GRADLE_USER_HOME/caches/modules-2/files-2.1/com.android.tools.build/apksig/9.2.1" -type f -name 'apksig-9.2.1.jar' -print -quit)"
[ -f "$APKSIG_JAR" ] || die "locked apksig 9.2.1 dependency is missing"
rm -rf "$KIT_ROOT/workspace/apksig-helper"
mkdir -p "$KIT_ROOT/workspace/apksig-helper"
javac -cp "$APKSIG_JAR" -d "$KIT_ROOT/workspace/apksig-helper" "$KIT_ROOT/tools/ApkSignerDigest.java"
printf '%s\n' "$APKSIG_JAR" > "$KIT_ROOT/workspace/apksig-helper/apksig-classpath.txt"

log "building locked UN1CA tools"
unica build_dependencies
unica build_dependencies --check-tools
log "build tools ready"
