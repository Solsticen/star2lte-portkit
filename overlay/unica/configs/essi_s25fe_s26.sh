# Copyright (c) 2026
# SPDX-License-Identifier: GPL-3.0-or-later

# Reuse the known-booting Android 16 ESSI compatibility matrix, then replace
# its source firmware with the pinned S25 FE core and add the S26+ donor.
# Firmware inventory reports any S25 FE feature values that differ from this
# seed before a release build is accepted.
source "$SRC_DIR/unica/configs/essi.sh" || return 1

SOURCE_FIRMWARE="SM-S731B/EUX/00000000"
SOURCE_EXTRA_FIRMWARES=("SM-S947B/EUX/00000000")
SOURCE_PLATFORM_SDK_VERSION=36
SOURCE_PRODUCT_SHIPPING_API_LEVEL=36
SOURCE_BOARD_API_LEVEL=34
SOURCE_SUPER_GROUP_NAME="group_basic"
