#!/sbin/sh
set -eu
[ -x /sbin/twrp ]
[ "$(getprop ro.boot.em.model)" = SM-G965F ]
EXPORT=/data/local/tmp/portkit-bluetooth-vk1-symbols-v4
cd "$EXPORT"
echo BEGIN_BT_LINKER_LIST
cat _system_lib64_libbluetooth_jni.so.list
echo END_BT_LINKER_LIST
echo BEGIN_BT_CLOSURE_HASHES
sha256sum _*
echo END_BT_CLOSURE_HASHES
