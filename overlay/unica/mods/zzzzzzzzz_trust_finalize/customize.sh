SKIPUNZIP=1

[ "$TARGET_CODENAME" = "star2lte" ] || return 0
[ "${PORTKIT_TRUST_PROFILE:-false}" = "true" ] || return 0

# Remove identity/integrity claims which the unlocked S9+ hardware cannot
# truthfully provide. Runtime ro.boot.* values must come from the boot chain.
for PARTITION in system product system_ext system_dlkm vendor vendor_dlkm odm odm_dlkm; do
    for PROP in \
        persist.sys.unica.pif \
        persist.sys.pif.version \
        persist.sys.pif.fingerprint \
        persist.sys.pif.product \
        persist.sys.pif.device \
        persist.sys.pif.manufacturer \
        persist.sys.pif.brand \
        persist.sys.pif.model \
        persist.sys.pif.release \
        persist.sys.pif.incremental \
        persist.sys.pif.id \
        persist.sys.pif.security_patch \
        persist.sys.pif.first_api_level \
        ro.boot.flash.locked \
        ro.boot.vbmeta.device_state \
        ro.boot.verifiedbootstate \
        persist.sys.disable_rescue; do
        SET_PROP "$PARTITION" "$PROP" --delete
    done
    SET_PROP "$PARTITION" "ro.control_privapp_permissions" "enforce"
done

# The upstream Exynos9810 compatibility layer carries broad permissive-domain
# declarations from bring-up. Its explicit allow rules remain; release images
# must not silently exempt init, system_server, adbd, graphics or media domains.
while IFS= read -r CIL; do
    sed -i -E '/^[[:space:]]*\(typepermissive[[:space:]]+[^)]+\)[[:space:]]*$/d' "$CIL"
done < <(find "$WORK_DIR" -type f -name '*.cil')

if grep -R -n -E --include='*.cil' '^[[:space:]]*\(typepermissive[[:space:]]+[^)]+\)' "$WORK_DIR"; then
    LOGE "SELinux permissive-domain declaration survived trust finalization"
    return 1
fi

LOG "- Removed spoofed integrity props and SELinux permissive-domain exceptions"

# Patched VINTF XMLs must retain the platform /vendor/etc/vintf context.
# vendor_file blocks servicemanager from parsing the whole device manifest.
type _EXYNOS9810_FINAL_SET_METADATA >/dev/null 2>&1 || {
    LOGE "Exynos9810 metadata helper is missing for VINTF finalization"
    return 1
}
for NAME in android.hardware.cas@1.2-service.xml android.hardware.dumpstate@1.1-service-lazy.xml android.hardware.wifi.supplicant.xml; do
    [ -f "$WORK_DIR/vendor/etc/vintf/manifest/$NAME" ] || {
        LOGE "Required VINTF XML is missing: $NAME"
        return 1
    }
    _EXYNOS9810_FINAL_SET_METADATA vendor "etc/vintf/manifest/$NAME" \
        0 0 644 u:object_r:vendor_configs_file:s0 || return 1
done
LOG "- Corrected patched vendor VINTF XML metadata"
