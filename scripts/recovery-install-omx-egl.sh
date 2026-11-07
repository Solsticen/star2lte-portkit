#!/sbin/sh
set -eu
[ -x /sbin/twrp ]
[ "$(getprop ro.boot.em.model)" = SM-G965F ]
SRC=/data/local/tmp/portkit-omx-egl-probe/payload
DEST=/system_root/system/lib/native32
SAVE=/cache/portkit-omx-egl-before
mountpoint -q /system_root
[ ! -e "$SAVE" ]
[ "$(sha256sum /system_root/system/etc/ld.config.arm.txt | cut -d ' ' -f 1)" = ccd73f8bd61854bae47871a029b8ad1bbf0727726561934b1a555c940f2b4b5a ]
[ "$(sha256sum "$SRC/payload.tsv" | cut -d ' ' -f 1)" = f3cd3d7cd871562b57d59c71e73c929e5b1d2dcdedcdf5fafa138153ceb2d472 ]
while IFS='|' read -r NAME HASH; do
    case "$NAME" in */*|..*|"") exit 1 ;; esac
    [ ! -e "$DEST/$NAME" ]
    [ "$(sha256sum "$SRC/$NAME" | cut -d ' ' -f 1)" = "$HASH" ]
done < "$SRC/payload.tsv"
[ "$(sha256sum "$SRC/ld.config.arm.txt" | cut -d ' ' -f 1)" = 41c14cf5eb556c3ab8cba39d2a4a5a026218b218357fa8f8eb6b79026a4b1459 ]
mkdir "$SAVE"
cp -p /system_root/system/etc/ld.config.arm.txt "$SAVE/ld.config.arm.txt"
cp "$SRC/payload.tsv" "$SAVE/added-files.tsv"
mount -o remount,rw /system_root
trap 'sync; mount -o remount,ro /system_root' EXIT
while IFS='|' read -r NAME HASH; do
    cp "$SRC/$NAME" "$DEST/$NAME"
    chown 0:0 "$DEST/$NAME"
    chmod 0644 "$DEST/$NAME"
    chcon u:object_r:system_lib_file:s0 "$DEST/$NAME"
    [ "$(sha256sum "$DEST/$NAME" | cut -d ' ' -f 1)" = "$HASH" ]
done < "$SAVE/added-files.tsv"
cp "$SRC/ld.config.arm.txt" /system_root/system/etc/ld.config.arm.txt
chown 0:0 /system_root/system/etc/ld.config.arm.txt
chmod 0644 /system_root/system/etc/ld.config.arm.txt
chcon u:object_r:system_linker_config_file:s0 /system_root/system/etc/ld.config.arm.txt
[ "$(sha256sum /system_root/system/etc/ld.config.arm.txt | cut -d ' ' -f 1)" = 41c14cf5eb556c3ab8cba39d2a4a5a026218b218357fa8f8eb6b79026a4b1459 ]
echo GENUINE_PUBLIC_EGL_WRAPPERS_INSTALLED
