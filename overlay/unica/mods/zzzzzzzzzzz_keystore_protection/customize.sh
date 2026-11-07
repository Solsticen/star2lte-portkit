SKIPUNZIP=1
[ "$TARGET_CODENAME" = star2lte ] || return 0
[ "${PORTKIT_TRUST_PROFILE:-false}" = true ] || return 0
type _EXYNOS9810_REPLACE_SMALI_METHOD >/dev/null 2>&1 || return 1
DECODE_APK system system/framework/services.jar || return 1
SP_SMALI=$(find "$APKTOOL_DIR/system/framework/services.jar" -path '*/com/android/server/locksettings/SyntheticPasswordManager.smali' | head -n 1)
[ -f "$SP_SMALI" ] || return 1
for SP_PAIR in \
    'createSpBlob(Ljava/lang/String;[B[BJ)[B:811a9b591b23d4ec8317e04f999830f6e1ff54d17e3b57073fe84450e310fb0d' \
    'decryptSpBlob(Ljava/lang/String;[B[B)[B:dbe5d76897c6c7f7fdfa0fe8add86066bb65c55d583cd81cc1f526d63dfa7e5d'; do
    SP_METHOD=${SP_PAIR%:*}
    SP_HASH=${SP_PAIR##*:}
    SP_BODY="$MODPATH/${SP_METHOD%%(*}.smali-body"
    [ "$(sha256sum "$SP_BODY" | cut -d ' ' -f 1)" = "$SP_HASH" ] || return 1
    grep -q 'Ljava/security/KeyStore;' "$SP_BODY" || return 1
    _EXYNOS9810_REPLACE_SMALI_METHOD "$SP_SMALI" "$SP_METHOD" "$(cat "$SP_BODY")" || return 1
done
LOG '- Restored donor Keystore protection for synthetic-password blobs'
unset SP_SMALI SP_PAIR SP_METHOD SP_HASH SP_BODY
