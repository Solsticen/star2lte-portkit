#!/sbin/sh
set -eu
[ -x /sbin/twrp ]
[ "$(getprop ro.boot.em.model)" = SM-G965F ]
SRC=/data/local/tmp/portkit-camera-ui-probe/payload
DEST=/system_root/system/lib/native32
SAVE=/cache/portkit-camera-ui-before
mountpoint -q /system_root
[ ! -e "$SAVE" ]
[ "$(sha256sum /system_root/system/etc/ld.config.arm.txt | cut -d ' ' -f 1)" = ccd73f8bd61854bae47871a029b8ad1bbf0727726561934b1a555c940f2b4b5a ]
[ "$(sha256sum "$SRC/payload.tsv" | cut -d ' ' -f 1)" = c4271a7d08b031e34e902f639c3c723372502586920e994ea2d53f7cbb978174 ]
while IFS='|' read -r NAME HASH; do
    case "$NAME" in */*|..*|"") exit 1 ;; esac
    [ ! -e "$DEST/$NAME" ]
    [ "$(sha256sum "$SRC/$NAME" | cut -d ' ' -f 1)" = "$HASH" ]
done < "$SRC/payload.tsv"
mkdir "$SAVE"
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
echo PRIVATE_CAMERA_UI_FILES_INSTALLED_NO_NAMESPACE_CHANGE
