#!/usr/bin/env bash
set -euo pipefail
# shellcheck disable=SC1091
source "$(dirname "$0")/lib.sh"
require_linux

BUNDLE="$KIT_ROOT/cache/source/un1ca-9810-cfacafeb.bundle"
if [ ! -d "$SOURCE_DIR/.git" ]; then
    log "importing locked shallow source bundle"
    mkdir -p "$(dirname "$SOURCE_DIR")"
    git init -q -b port-kit-base "$SOURCE_DIR"
    "$PYTHON_BIN" "$KIT_ROOT/tools/import_bundle_snapshot.py" \
        "$BUNDLE" "$PORTKIT_BASE_COMMIT" refs/heads/port-kit-base | \
        git -C "$SOURCE_DIR" index-pack --stdin --fix-thin >/dev/null
    printf '%s\n' "$PORTKIT_BASE_COMMIT" > "$SOURCE_DIR/.git/shallow"
    git -C "$SOURCE_DIR" update-ref refs/heads/port-kit-base "$PORTKIT_BASE_COMMIT"
    git -C "$SOURCE_DIR" symbolic-ref HEAD refs/heads/port-kit-base
    GIT_LFS_SKIP_SMUDGE=1 git -C "$SOURCE_DIR" reset --hard -q "$PORTKIT_BASE_COMMIT"
fi
[ "$(git -C "$SOURCE_DIR" rev-parse HEAD)" = "$PORTKIT_BASE_COMMIT" ] || die "unexpected source HEAD"
[ "$(git -C "$SOURCE_DIR" rev-parse HEAD^{tree})" = "$(git -C "$SOURCE_DIR" show -s --format=%T "$PORTKIT_BASE_COMMIT")" ] || \
    die "source tree does not match the locked commit"

log "materializing locked Git LFS payload"
read -r LFS_ARCHIVE LFS_PATH_COUNT LFS_MATERIALIZED_BYTES < <("$PYTHON_BIN" - "$KIT_ROOT/manifests/source-lock.json" <<'PY'
import json, sys
item = json.load(open(sys.argv[1])).get("git_lfs")
if not item:
    raise SystemExit("source lock has no Git LFS snapshot")
print(item["archive"], item["path_count"], item["materialized_bytes"])
PY
)
command -v git-lfs >/dev/null || die "git-lfs is unavailable"
mkdir -p "$SOURCE_DIR/.git/lfs"
tar -xf "$KIT_ROOT/$LFS_ARCHIVE" -C "$SOURCE_DIR/.git/lfs"
git -C "$SOURCE_DIR" lfs install --local >/dev/null
git -C "$SOURCE_DIR" lfs checkout >/dev/null

log "installing locked submodule archives"
while IFS=$'\t' read -r REL ARCHIVE LOCKED_COMMIT; do
    TARGET="$SOURCE_DIR/$REL"
    case "$TARGET" in "$SOURCE_DIR"/*) ;; *) die "unsafe submodule target" ;; esac
    if [ -f "$TARGET/.portkit-commit" ] && [ "$(cat "$TARGET/.portkit-commit")" = "$(basename "$ARCHIVE" .zip)" ]; then
        continue
    fi
    rm -rf "$TARGET"
    mkdir -p "$TARGET"
    case "$ARCHIVE" in
        *.tar.gz)
            tar -xzf "$KIT_ROOT/$ARCHIVE" -C "$TARGET"
            ;;
        *.zip)
            TMP="$(mktemp -d "$SOURCE_DIR/.submodule.XXXXXX")"
            unzip -q "$KIT_ROOT/$ARCHIVE" -d "$TMP"
            ROOT="$(find "$TMP" -mindepth 1 -maxdepth 1 -type d | head -n 1)"
            [ -n "$ROOT" ] || die "archive has no root directory: $ARCHIVE"
            cp -a "$ROOT/." "$TARGET/"
            rm -rf "$TMP"
            ;;
        *) die "unsupported locked source archive: $ARCHIVE" ;;
    esac
    if [ -f "$TARGET/.portkit-recursive-manifest.json" ]; then
        "$PYTHON_BIN" "$KIT_ROOT/tools/restore_recursive_git_snapshot.py" "$TARGET" "$LOCKED_COMMIT"
    fi
    printf '%s\n' "$(basename "$ARCHIVE" .zip)" > "$TARGET/.portkit-commit"
    git -C "$TARGET" init -q
    git -C "$TARGET" config user.name port-kit
    git -C "$TARGET" config user.email port-kit@localhost
    git -C "$TARGET" add -A
    git -C "$TARGET" commit -qm "locked archive $(basename "$ARCHIVE")"
done < <("$PYTHON_BIN" - "$KIT_ROOT/manifests/source-lock.json" <<'PY'
import json, sys
for item in json.load(open(sys.argv[1]))["submodules"]:
    print(item["path"] + "\t" + item["archive"] + "\t" + item["commit"])
PY
)

log "installing locked nested source dependencies"
while IFS=$'\t' read -r INSTALL_PATH ARCHIVE; do
    TARGET="$SOURCE_DIR/$INSTALL_PATH"
    case "$TARGET" in "$SOURCE_DIR"/*) ;; *) die "unsafe nested dependency target" ;; esac
    mkdir -p "$TARGET"
    unzip -qo "$KIT_ROOT/$ARCHIVE" -d "$TARGET"
done < <("$PYTHON_BIN" - "$KIT_ROOT/manifests/source-lock.json" <<'PY'
import json, sys
for item in json.load(open(sys.argv[1]))["nested_dependencies"]:
    print(item["parent_path"] + "/" + item["path"] + "\t" + item["archive"])
PY
)

# GitHub source archives materialize symlinks as tiny text files on Windows.
# Replace the two signapk links with the exact files from the pinned AOSP tree.
while IFS=$'\t' read -r SOURCE_FILE DESTINATION_FILE; do
    SOURCE_PATH="$SOURCE_DIR/$SOURCE_FILE"
    DESTINATION_PATH="$SOURCE_DIR/$DESTINATION_FILE"
    [ -f "$SOURCE_PATH" ] || die "nested source file is missing: $SOURCE_FILE"
    mkdir -p "$(dirname "$DESTINATION_PATH")"
    rm -f "$DESTINATION_PATH"
    cp -a "$SOURCE_PATH" "$DESTINATION_PATH"
done < <("$PYTHON_BIN" - "$KIT_ROOT/manifests/source-lock.json" <<'PY'
import json, sys
for item in json.load(open(sys.argv[1]))["nested_dependencies"]:
    for copy in item.get("copies", []):
        print(copy["from"] + "\t" + copy["to"])
PY
)

"$PYTHON_BIN" "$KIT_ROOT/tools/verify_lfs_checkout.py" "$SOURCE_DIR" \
    --expected-count "$LFS_PATH_COUNT" --expected-bytes "$LFS_MATERIALIZED_BYTES"

find "$SOURCE_DIR/external" -path '*/.git' -prune -o -type f -name gradlew -exec chmod 0755 {} +
find "$SOURCE_DIR/scripts" -path '*/.git' -prune -o -type f -name '*.sh' -exec chmod 0755 {} +
chmod 0755 "$SOURCE_DIR/buildenv.sh"

"$PYTHON_BIN" "$KIT_ROOT/tools/portkit.py" patch-source --source "$SOURCE_DIR"
log "source prepared at $SOURCE_DIR"
