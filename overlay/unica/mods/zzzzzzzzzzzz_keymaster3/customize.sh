SKIPUNZIP=1
[ "$TARGET_CODENAME" = star2lte ] || return 0
[ "${PORTKIT_TRUST_PROFILE:-false}" = true ] || return 0
type _EXYNOS9810_FINAL_SET_METADATA >/dev/null 2>&1 || return 1
# Keep KM3 libraries private so the legacy implementation cannot replace
# dependencies used by the separate KM4 software service.
for KM3_ROW in \
    'bin/hw/android.hardware.keymaster@3.0-service|unica/patches/exynos9810_device_stack/embedded/exynos9810_legacy_port/device_port/device/common/vendor/bin/hw/android.hardware.keymaster@3.0-service|cda60b4687dc3edc035f312ce6c6b708ceb0320a5f9315c7da47ebe2e864d538' \
    'lib64/keymaster3/android.hardware.keymaster@3.0.so|unica/patches/exynos9810_device_stack/embedded/exynos9810_legacy_port/vendor/lib64/android.hardware.keymaster@3.0.so|79c66c36a2ca3758db917d5a7de2042c62fcddb72607ebcb82685004941d4326' \
    'lib64/hw/android.hardware.keymaster@3.0-impl.so|unica/patches/exynos9810_device_stack/embedded/exynos9810_legacy_port/device_port/device/common/vendor/lib64/hw/android.hardware.keymaster@3.0-impl.so|9a41b1662f4354e7bec328e97466f3cbfc30f51421a3db744bc184b810c11513' \
    'lib64/keymaster3/libsoftkeymasterdevice.so|unica/patches/exynos9810_device_stack/embedded/exynos9810_legacy_port/device_port/device/common/vendor/lib64/libsoftkeymasterdevice.so|10196d83483c150108486785b14382d07d42dc6626c2e7f440b91d532837ec1f' \
    'lib64/keymaster3/libkeymaster_messages.so|unica/patches/exynos9810_device_stack/embedded/exynos9810_legacy_port/vendor/lib64/libkeymaster_messages.so|43ebcd85662e664da1e47b2ca57fc9edbc57085dfd2cbb5ee4aaa949f54e68df' \
    'lib64/keymaster3/libkeymaster_portable.so|unica/patches/exynos9810_device_stack/embedded/exynos9810_legacy_port/device_port/device/common/vendor/lib64/libkeymaster_portable.so|b09668b2330d8c33205931459539764975e90ad6950f5ec3a85466bc54111628' \
    'lib64/keymaster3/libpuresoftkeymasterdevice.so|unica/patches/exynos9810_device_stack/embedded/exynos9810_legacy_port/device_port/device/common/vendor/lib64/libpuresoftkeymasterdevice.so|2d36625a8d2d7637c3056c21d0901539a3479272942b493f0edaa349c8771919' \
    'lib64/keymaster3/libkeymaster3device.so|unica/patches/exynos9810_device_stack/embedded/exynos9810_legacy_port/device_port/device/common/vendor/lib64/libkeymaster3device.so|e9ac9cd8eae64ac82434710a71cf500bd4a931272d9bdff4acd3ce0e1846ee92' \
    'lib64/keymaster3/libskeymaster3device.so|unica/patches/exynos9810_device_stack/embedded/exynos9810_legacy_port/device_port/device/common/vendor/lib64/libskeymaster3device.so|43c2cda77b0cc0532597577744932f9efdd3cb78b20549b4d8fcac3c4e6aaa79' \
    'lib64/hw/keystore.mdfpp.so|unica/patches/exynos9810_device_stack/embedded/exynos9810_legacy_port/device_port/device/star2lte/vendor/lib64/hw/keystore.mdfpp.so|9f3f1567ccf9a24e00b111b9a08fc885147e497a964f2a0a0729fb6fc423f02b' \
    'lib64/keymaster3/libkeymaster_helper_vendor.so|unica/patches/exynos9810_device_stack/embedded/exynos9810_legacy_port/device_port/device/common/vendor/lib64/libkeymaster_helper_vendor.so|b86bf2bb807266530dda3fe489b6ed1575382f24c2c21962f4a7f30011dd3d7f' \
    'lib64/keymaster3/libMcClient.so|unica/patches/exynos9810_device_stack/embedded/exynos9810_legacy_port/vendor/lib64/libMcClient.so|bdda31c5ce4fba8aa87dd65e42cd170e3d1216f04dd4f26d7fe52a7caa8ef71b' \
    'lib64/keymaster3/libkeymaster2_mdfpp.so|unica/patches/exynos9810_device_stack/embedded/exynos9810_legacy_port/device_port/device/common/vendor/lib64/libkeymaster2_mdfpp.so|23629fbdd4e828df97a7a2eb549dadf86177652a973ceef80abee85689b1f9ad'; do
    IFS='|' read -r KM3_DEST KM3_SOURCE KM3_HASH <<< "$KM3_ROW"
    [ "$(sha256sum "$SRC_DIR/$KM3_SOURCE" | cut -d ' ' -f 1)" = "$KM3_HASH" ] || return 1
    mkdir -p "$(dirname "$WORK_DIR/vendor/$KM3_DEST")" || return 1
    cp -f "$SRC_DIR/$KM3_SOURCE" "$WORK_DIR/vendor/$KM3_DEST" || return 1
    case "$KM3_DEST" in
        bin/*) KM3_MODE=755; KM3_GROUP=2000; KM3_LABEL=hal_keymaster_default_exec ;;
        *) KM3_MODE=644; KM3_GROUP=0; KM3_LABEL=vendor_file ;;
    esac
    _EXYNOS9810_FINAL_SET_METADATA vendor "vendor/$KM3_DEST" 0 "$KM3_GROUP" "$KM3_MODE" "u:object_r:$KM3_LABEL:s0" || return 1
done
_EXYNOS9810_FINAL_SET_METADATA vendor vendor/lib64/keymaster3 0 0 755 u:object_r:vendor_file:s0 || return 1
# Pinned RUNPATH-only ELF edits keep dependencies in the KM3 private directory.
[ "$(sha256sum "$WORK_DIR/vendor/bin/hw/android.hardware.keymaster@3.0-service" | cut -d ' ' -f 1)" = cda60b4687dc3edc035f312ce6c6b708ceb0320a5f9315c7da47ebe2e864d538 ] || return 1
[ "$(sha256sum "$MODPATH/runpath-elfs/bin/hw/android.hardware.keymaster@3.0-service" | cut -d ' ' -f 1)" = 1ff0db6bb16735fe3fcc9d63aa380e67e2475519a7a75c39d3dac1e072330627 ] || return 1
cp -f "$MODPATH/runpath-elfs/bin/hw/android.hardware.keymaster@3.0-service" "$WORK_DIR/vendor/bin/hw/android.hardware.keymaster@3.0-service" || return 1
[ "$(sha256sum "$WORK_DIR/vendor/lib64/hw/android.hardware.keymaster@3.0-impl.so" | cut -d ' ' -f 1)" = 9a41b1662f4354e7bec328e97466f3cbfc30f51421a3db744bc184b810c11513 ] || return 1
[ "$(sha256sum "$MODPATH/runpath-elfs/lib64/hw/android.hardware.keymaster@3.0-impl.so" | cut -d ' ' -f 1)" = a64c18acf0a8ab4220a00c638144a8fb853fb801305bb0f2a499d3a9acb5f75d ] || return 1
cp -f "$MODPATH/runpath-elfs/lib64/hw/android.hardware.keymaster@3.0-impl.so" "$WORK_DIR/vendor/lib64/hw/android.hardware.keymaster@3.0-impl.so" || return 1
[ "$(sha256sum "$WORK_DIR/vendor/lib64/hw/keystore.mdfpp.so" | cut -d ' ' -f 1)" = 9f3f1567ccf9a24e00b111b9a08fc885147e497a964f2a0a0729fb6fc423f02b ] || return 1
[ "$(sha256sum "$MODPATH/runpath-elfs/lib64/hw/keystore.mdfpp.so" | cut -d ' ' -f 1)" = 3b66fca755d725bdbab7941648a2b10ead140893f9bddc5409d0ff8c443eca7c ] || return 1
cp -f "$MODPATH/runpath-elfs/lib64/hw/keystore.mdfpp.so" "$WORK_DIR/vendor/lib64/hw/keystore.mdfpp.so" || return 1
[ "$(sha256sum "$WORK_DIR/vendor/lib64/keymaster3/android.hardware.keymaster@3.0.so" | cut -d ' ' -f 1)" = 79c66c36a2ca3758db917d5a7de2042c62fcddb72607ebcb82685004941d4326 ] || return 1
[ "$(sha256sum "$MODPATH/runpath-elfs/lib64/keymaster3/android.hardware.keymaster@3.0.so" | cut -d ' ' -f 1)" = c11dc09d0aed7840c404286505ee4d898357b1a0c0b1bc0d916b19966bf352a0 ] || return 1
cp -f "$MODPATH/runpath-elfs/lib64/keymaster3/android.hardware.keymaster@3.0.so" "$WORK_DIR/vendor/lib64/keymaster3/android.hardware.keymaster@3.0.so" || return 1
[ "$(sha256sum "$WORK_DIR/vendor/lib64/keymaster3/libMcClient.so" | cut -d ' ' -f 1)" = bdda31c5ce4fba8aa87dd65e42cd170e3d1216f04dd4f26d7fe52a7caa8ef71b ] || return 1
[ "$(sha256sum "$MODPATH/runpath-elfs/lib64/keymaster3/libMcClient.so" | cut -d ' ' -f 1)" = 0788d70bb6fa24c47bd0d529297755c39ecc8ff253556e01d4b5036b23bf8541 ] || return 1
cp -f "$MODPATH/runpath-elfs/lib64/keymaster3/libMcClient.so" "$WORK_DIR/vendor/lib64/keymaster3/libMcClient.so" || return 1
[ "$(sha256sum "$WORK_DIR/vendor/lib64/keymaster3/libkeymaster2_mdfpp.so" | cut -d ' ' -f 1)" = 23629fbdd4e828df97a7a2eb549dadf86177652a973ceef80abee85689b1f9ad ] || return 1
[ "$(sha256sum "$MODPATH/runpath-elfs/lib64/keymaster3/libkeymaster2_mdfpp.so" | cut -d ' ' -f 1)" = c550c350f6b1bc718baf5f8325a4d248fa76675330e3594d8e519ce1c8047a51 ] || return 1
cp -f "$MODPATH/runpath-elfs/lib64/keymaster3/libkeymaster2_mdfpp.so" "$WORK_DIR/vendor/lib64/keymaster3/libkeymaster2_mdfpp.so" || return 1
[ "$(sha256sum "$WORK_DIR/vendor/lib64/keymaster3/libkeymaster3device.so" | cut -d ' ' -f 1)" = e9ac9cd8eae64ac82434710a71cf500bd4a931272d9bdff4acd3ce0e1846ee92 ] || return 1
[ "$(sha256sum "$MODPATH/runpath-elfs/lib64/keymaster3/libkeymaster3device.so" | cut -d ' ' -f 1)" = cb6b826a7a96dd75188cf78642735bb18b8397b022c35fa68eebf85d905f8179 ] || return 1
cp -f "$MODPATH/runpath-elfs/lib64/keymaster3/libkeymaster3device.so" "$WORK_DIR/vendor/lib64/keymaster3/libkeymaster3device.so" || return 1
[ "$(sha256sum "$WORK_DIR/vendor/lib64/keymaster3/libkeymaster_helper_vendor.so" | cut -d ' ' -f 1)" = b86bf2bb807266530dda3fe489b6ed1575382f24c2c21962f4a7f30011dd3d7f ] || return 1
[ "$(sha256sum "$MODPATH/runpath-elfs/lib64/keymaster3/libkeymaster_helper_vendor.so" | cut -d ' ' -f 1)" = d9bc43b83a9d17d4188f6f7d4d6f577a33cc75ec273235014fded89c2d2c9afd ] || return 1
cp -f "$MODPATH/runpath-elfs/lib64/keymaster3/libkeymaster_helper_vendor.so" "$WORK_DIR/vendor/lib64/keymaster3/libkeymaster_helper_vendor.so" || return 1
[ "$(sha256sum "$WORK_DIR/vendor/lib64/keymaster3/libkeymaster_messages.so" | cut -d ' ' -f 1)" = 43ebcd85662e664da1e47b2ca57fc9edbc57085dfd2cbb5ee4aaa949f54e68df ] || return 1
[ "$(sha256sum "$MODPATH/runpath-elfs/lib64/keymaster3/libkeymaster_messages.so" | cut -d ' ' -f 1)" = 2aa01da42712cd44c24cdaf23c41125eab4e3399272ec86c93289054314772fe ] || return 1
cp -f "$MODPATH/runpath-elfs/lib64/keymaster3/libkeymaster_messages.so" "$WORK_DIR/vendor/lib64/keymaster3/libkeymaster_messages.so" || return 1
[ "$(sha256sum "$WORK_DIR/vendor/lib64/keymaster3/libkeymaster_portable.so" | cut -d ' ' -f 1)" = b09668b2330d8c33205931459539764975e90ad6950f5ec3a85466bc54111628 ] || return 1
[ "$(sha256sum "$MODPATH/runpath-elfs/lib64/keymaster3/libkeymaster_portable.so" | cut -d ' ' -f 1)" = e6197db76c7f1d288fef1aaf6c86a475dac34ff097979710c987bac06810dc3e ] || return 1
cp -f "$MODPATH/runpath-elfs/lib64/keymaster3/libkeymaster_portable.so" "$WORK_DIR/vendor/lib64/keymaster3/libkeymaster_portable.so" || return 1
[ "$(sha256sum "$WORK_DIR/vendor/lib64/keymaster3/libpuresoftkeymasterdevice.so" | cut -d ' ' -f 1)" = 2d36625a8d2d7637c3056c21d0901539a3479272942b493f0edaa349c8771919 ] || return 1
[ "$(sha256sum "$MODPATH/runpath-elfs/lib64/keymaster3/libpuresoftkeymasterdevice.so" | cut -d ' ' -f 1)" = 05936083515afdc8213d669358c0f51e469ddc6d31f0081f4990a93a9599f8ed ] || return 1
cp -f "$MODPATH/runpath-elfs/lib64/keymaster3/libpuresoftkeymasterdevice.so" "$WORK_DIR/vendor/lib64/keymaster3/libpuresoftkeymasterdevice.so" || return 1
[ "$(sha256sum "$WORK_DIR/vendor/lib64/keymaster3/libskeymaster3device.so" | cut -d ' ' -f 1)" = 43c2cda77b0cc0532597577744932f9efdd3cb78b20549b4d8fcac3c4e6aaa79 ] || return 1
[ "$(sha256sum "$MODPATH/runpath-elfs/lib64/keymaster3/libskeymaster3device.so" | cut -d ' ' -f 1)" = 7fbf0f4006b7bc747a5d6c1ac215f6ed0100d702fe73db399e7ca85680066bdf ] || return 1
cp -f "$MODPATH/runpath-elfs/lib64/keymaster3/libskeymaster3device.so" "$WORK_DIR/vendor/lib64/keymaster3/libskeymaster3device.so" || return 1
[ "$(sha256sum "$WORK_DIR/vendor/lib64/keymaster3/libsoftkeymasterdevice.so" | cut -d ' ' -f 1)" = 10196d83483c150108486785b14382d07d42dc6626c2e7f440b91d532837ec1f ] || return 1
[ "$(sha256sum "$MODPATH/runpath-elfs/lib64/keymaster3/libsoftkeymasterdevice.so" | cut -d ' ' -f 1)" = a64bd2f986e79d3aaf2a6856bf8c94b3d8ef05279026cd8ed7d616a88926a406 ] || return 1
cp -f "$MODPATH/runpath-elfs/lib64/keymaster3/libsoftkeymasterdevice.so" "$WORK_DIR/vendor/lib64/keymaster3/libsoftkeymasterdevice.so" || return 1
KM3_RC=android.hardware.keymaster@3.0-service.rc
[ "$(sha256sum "$MODPATH/$KM3_RC" | cut -d ' ' -f 1)" = 9a436ff1a596ae3d9a0f6a2919572a71ea4abd334aa0e6a0a986e75cc1b9b162 ] || return 1
cp -f "$MODPATH/$KM3_RC" "$WORK_DIR/vendor/etc/init/$KM3_RC" || return 1
_EXYNOS9810_FINAL_SET_METADATA vendor "vendor/etc/init/$KM3_RC" 0 0 644 u:object_r:vendor_configs_file:s0 || return 1
KM3_MANIFEST="$WORK_DIR/vendor/etc/vintf/manifest.xml"
[ -f "$KM3_MANIFEST" ] || return 1
KM3_BLOCK=$(sed -n '/<name>android.hardware.keymaster<\/name>/,/<\/hal>/p' "$KM3_MANIFEST")
grep -q '<version>4.0</version>' <<< "$KM3_BLOCK" || return 1
if ! grep -q '<version>3.0</version>' <<< "$KM3_BLOCK"; then
    sed -i '/<name>android.hardware.keymaster<\/name>/,/<\/hal>/ { /<version>4.0<\/version>/a\        <version>3.0</version>
    }' "$KM3_MANIFEST" || return 1
fi
if ! grep -q '@3.0::IKeymasterDevice/default' <<< "$KM3_BLOCK"; then
    sed -i '/<name>android.hardware.keymaster<\/name>/,/<\/hal>/ { /<fqname>@4.0::IKeymasterDevice\/default<\/fqname>/a\        <fqname>@3.0::IKeymasterDevice/default</fqname>
    }' "$KM3_MANIFEST" || return 1
fi
_EXYNOS9810_FINAL_SET_METADATA vendor vendor/etc/vintf/manifest.xml 0 0 644 u:object_r:vendor_configs_file:s0 || return 1
LOG '- Restored legacy KM3 service and manifest; runtime security level still requires validation'
unset KM3_ROW KM3_DEST KM3_SOURCE KM3_HASH KM3_MODE KM3_GROUP KM3_LABEL KM3_RC KM3_MANIFEST KM3_BLOCK
