#!/sbin/sh
set -eu
[ -x /sbin/twrp ]
[ "$(getprop ro.boot.em.model)" = SM-G965F ]
DEST=/system_root/system/lib/native32
MANIFEST=/cache/portkit-camera-ui-before/added-files.tsv
mountpoint -q /system_root
[ "$(sha256sum "$MANIFEST" | cut -d ' ' -f 1)" = c4271a7d08b031e34e902f639c3c723372502586920e994ea2d53f7cbb978174 ]
while IFS='|' read -r NAME HASH; do
    case "$NAME" in */*|..*|"") exit 1 ;; esac
    [ "$(sha256sum "$DEST/$NAME" | cut -d ' ' -f 1)" = "$HASH" ]
done < "$MANIFEST"
mount -o remount,rw /system_root
trap 'sync; mount -o remount,ro /system_root' EXIT
while IFS='|' read -r NAME HASH; do
    rm "$DEST/$NAME"
done < "$MANIFEST"
echo ONLY_NEW_CAMERA_UI_FILES_REMOVED
