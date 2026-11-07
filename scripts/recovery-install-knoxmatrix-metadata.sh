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

[ "$(sha "$TARGET")" = fec737d0e580b7234f3b2643fad19f3b0180375a96d71cdd6ce2d6bd216a4722 ]
[ "$(sha "$PAYLOAD")" = e95569e59f509c0f1a3c1069e8ba773007a206f9506aebaf2a2f9faecb887018 ]
if [ "${1:-}" = --check ]; then echo KNOXMATRIX_METADATA_PRECHECK_PASS; exit 0; fi
mkdir -p "$SAVE"
chmod 0700 "$SAVE"
[ -e "$SAVE/build.prop" ] || cp "$TARGET" "$SAVE/build.prop"
[ "$(sha "$SAVE/build.prop")" = fec737d0e580b7234f3b2643fad19f3b0180375a96d71cdd6ce2d6bd216a4722 ]
done_ok=0
finish() {
 result=$?
 trap - EXIT
 set +e
 if [ "$done_ok" != 1 ]; then put "$SAVE/build.prop" || result=1; fi
 sync
 mount -o remount,ro /system_root || result=1
 exit "$result"
}
mount -o remount,rw /system_root
trap finish EXIT
put "$PAYLOAD"
[ "$(sha "$TARGET")" = e95569e59f509c0f1a3c1069e8ba773007a206f9506aebaf2a2f9faecb887018 ]
done_ok=1
echo KNOXMATRIX_METADATA_INSTALLED
