SKIPUNZIP=1
[ "$TARGET_CODENAME" = star2lte ] || return 0
[ "${PORTKIT_TRUST_PROFILE:-false}" = true ] || return 0
type _EXYNOS9810_FINAL_SET_METADATA >/dev/null 2>&1 || return 1
if [ -e "$WORK_DIR/system/system/lib64/vendor.samsung.hardware.security.sem@1.0.so" ]; then
 [ "$(sha256sum "$WORK_DIR/system/system/lib64/vendor.samsung.hardware.security.sem@1.0.so" | cut -d ' ' -f 1)" = e52073ba76b24582417c3e2fe322cd6051bc75f01a391292f70b9d2e53a6a04b ] || return 1
fi
case "$(sha256sum "$WORK_DIR/system/system/lib64/libsec_semAidl.so" | cut -d ' ' -f 1)" in 3cae2aaf5f5d67997883b901e65e0af5af9584dfaa964075d3e2ae6477bc90bd|6a960a0e684daff3c0abdc6f64601c4e201cd9f663969709acc75d87bdda0cc3) ;; *) return 1 ;; esac
[ "$(sha256sum "$MODPATH/payload/libsec_semAidl.so" | cut -d ' ' -f 1)" = 6a960a0e684daff3c0abdc6f64601c4e201cd9f663969709acc75d87bdda0cc3 ] || return 1
cp "$MODPATH/payload/libsec_semAidl.so" "$WORK_DIR/system/system/lib64/libsec_semAidl.so" || return 1
_EXYNOS9810_FINAL_SET_METADATA system system/system/lib64/libsec_semAidl.so 0 0 644 u:object_r:system_lib_file:s0 || return 1
[ "$(sha256sum "$MODPATH/payload/vendor.samsung.hardware.security.sem@1.0.so" | cut -d ' ' -f 1)" = e52073ba76b24582417c3e2fe322cd6051bc75f01a391292f70b9d2e53a6a04b ] || return 1
cp "$MODPATH/payload/vendor.samsung.hardware.security.sem@1.0.so" "$WORK_DIR/system/system/lib64/vendor.samsung.hardware.security.sem@1.0.so" || return 1
_EXYNOS9810_FINAL_SET_METADATA system system/system/lib64/vendor.samsung.hardware.security.sem@1.0.so 0 0 644 u:object_r:system_lib_file:s0 || return 1
LOG '- Routed existing SEM C ABI through original HIDL1.0 frontend; native backend statuses preserved'
