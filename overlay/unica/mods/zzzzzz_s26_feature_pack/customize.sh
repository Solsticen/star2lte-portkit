SKIPUNZIP=1

[ "$TARGET_CODENAME" = "star2lte" ] || return 0
[ -f "$SRC_DIR/.portkit-build-mode" ] || return 0
[ "$(cat "$SRC_DIR/.portkit-build-mode" 2>/dev/null)" = "feature" ] || return 0
[ "$TARGET_PLATFORM" = "exynos9810" ] || return 0

S26_SOURCE="SM-S947B/EUX"
S26_ROOT="$FW_DIR/SM-S947B_EUX"
[ -d "$S26_ROOT" ] || {
    LOGE "Pinned S26+ firmware has not been extracted: $S26_ROOT"
    return 1
}

# Media is data-only and is the fixed, low-risk part of the feature pack.
if [ -d "$S26_ROOT/product/media" ] || [ -d "$S26_ROOT/system/system/product/media" ]; then
    LOG "- Importing S26+ product media"
    ADD_TO_WORK_DIR "$S26_SOURCE" "product" "media" || return 1
else
    LOGW "S26+ product/media is absent; continuing without media replacement"
fi

# Additional apps/resources are opt-in. inventory_firmware writes candidates;
# only paths in this reviewed TSV are copied. Vendor/ODM/kernel paths are
# rejected here even if somebody edits the TSV incorrectly.
ALLOWLIST="$MODPATH/allowlist.tsv"
[ -f "$ALLOWLIST" ] || return 0

while IFS=$'\t' read -r PARTITION RELPATH COMMENT; do
    [ -n "$PARTITION" ] || continue
    [[ "$PARTITION" = \#* ]] && continue
    case "$PARTITION" in
        system|product|system_ext) ;;
        *)
            LOGE "S26 feature allowlist uses forbidden partition: $PARTITION"
            return 1
            ;;
    esac
    case "$RELPATH" in
        ""|/*|*".."*)
            LOGE "S26 feature allowlist has unsafe path: $RELPATH"
            return 1
            ;;
    esac
    LOG "- Importing approved S26+ payload: $PARTITION/$RELPATH"
    ADD_TO_WORK_DIR "$S26_SOURCE" "$PARTITION" "$RELPATH" || return 1
done < "$ALLOWLIST"
