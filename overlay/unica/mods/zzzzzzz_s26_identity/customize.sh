SKIPUNZIP=1

[ "$TARGET_CODENAME" = "star2lte" ] || return 0
# The control build is deliberately hardware-first. Do not apply the S26+
# public identity until the S25 FE core has booted on a real Exynos9810.
[ -f "$SRC_DIR/.portkit-build-mode" ] || return 0
[ "$(cat "$SRC_DIR/.portkit-build-mode" 2>/dev/null)" = "feature" ] || return 0

EXPECTED_MODEL="SM-S947B"
EXPECTED_DEVICE="m2s"
EXPECTED_PRODUCT="m2sxxx"

for PARTITION in system product system_ext; do
    MODEL="$(GET_PROP "$PARTITION" "ro.product.$PARTITION.model")"
    DEVICE="$(GET_PROP "$PARTITION" "ro.product.$PARTITION.device")"
    NAME="$(GET_PROP "$PARTITION" "ro.product.$PARTITION.name")"
    [ "$MODEL" = "$EXPECTED_MODEL" ] || {
        LOGE "S26 identity missing from $PARTITION: model=$MODEL"
        return 1
    }
    [ "$DEVICE" = "$EXPECTED_DEVICE" ] || {
        LOGE "S26 identity missing from $PARTITION: device=$DEVICE"
        return 1
    }
    [ "$NAME" = "$EXPECTED_PRODUCT" ] || {
        LOGE "S26 identity missing from $PARTITION: name=$NAME"
        return 1
    }
done

# Framework Build.MODEL/DEVICE/PRODUCT fallback keys. Do not set their vendor,
# odm, boot, hardware or board equivalents.
SET_PROP "system" "ro.product.model" "$EXPECTED_MODEL"
SET_PROP "system" "ro.product.device" "$EXPECTED_DEVICE"
SET_PROP "system" "ro.product.name" "$EXPECTED_PRODUCT"
SET_PROP "system" "ro.product.brand" "samsung"
SET_PROP "system" "ro.product.manufacturer" "samsung"

LOG "- Public Android identity locked to $EXPECTED_MODEL/$EXPECTED_PRODUCT/$EXPECTED_DEVICE"
