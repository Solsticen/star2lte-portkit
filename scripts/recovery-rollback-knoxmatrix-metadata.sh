#!/sbin/sh
set -eu
[ -x /sbin/twrp ]
[ "$(getprop ro.boot.em.model)" = SM-G965F ]
mountpoint -q /system_root
TARGET=/system_root/system/build.prop
SAVE=/cache/portkit-knoxmatrix-metadata-before
PAYLOAD=/data/local/tmp/portkit-knoxmatrix-metadata/system-build.prop
sha() { sha256sum "$1" | cut -d ' ' -f 1; }
put() {
 cp "$1" "$TARGET.portkit-km-next"
 chown 0:0 "$TARGET.portkit-km-next"
 chmod 0644 "$TARGET.portkit-km-next"
 chcon u:object_r:system_file:s0 "$TARGET.portkit-km-next" || true
 ls -lZ "$TARGET.portkit-km-next" | grep -q '[[:space:]]u:object_r:system_file:s0[[:space:]]'
 [ "$(sha "$1")" = "$(sha "$TARGET.portkit-km-next")" ]
 mv "$TARGET.portkit-km-next" "$TARGET"
}

[ "$(sha "$SAVE/build.prop")" = fec737d0e580b7234f3b2643fad19f3b0180375a96d71cdd6ce2d6bd216a4722 ]
case "$(sha "$TARGET")" in fec737d0e580b7234f3b2643fad19f3b0180375a96d71cdd6ce2d6bd216a4722|e95569e59f509c0f1a3c1069e8ba773007a206f9506aebaf2a2f9faecb887018) ;; *) exit 1 ;; esac
mount -o remount,rw /system_root
trap 'sync; mount -o remount,ro /system_root' EXIT
put "$SAVE/build.prop"
[ "$(sha "$TARGET")" = fec737d0e580b7234f3b2643fad19f3b0180375a96d71cdd6ce2d6bd216a4722 ]
echo KNOXMATRIX_METADATA_ROLLBACK_COMPLETE
