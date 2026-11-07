#!/sbin/sh
set -eu
[ "$(getprop ro.boot.em.model)" = SM-G965F ]
mountpoint -q /system_root
P=/system_root/system/system_ext/priv-app/SystemUI/SystemUI.apk
SRC=/data/local/tmp/portkit-systemui-face/SystemUI.apk
SAVE=/data/local/tmp/portkit-systemui-face/SystemUI-before.apk
sha() { sha256sum "$1" | cut -d ' ' -f 1; }
[ "$(sha "$P")" = 8f0edf82dde2a8c607617d477ee392c14bc51e00cd77ed0128774f5b0b0e7fe0 ]
[ "$(sha "$SRC")" = bf3a703a80136bdf3726089c3e65043f503e5f7cd68fe15d9b93b5df75e78743 ]
[ -e "$SAVE" ] || cp "$P" "$SAVE"
[ "$(sha "$SAVE")" = 8f0edf82dde2a8c607617d477ee392c14bc51e00cd77ed0128774f5b0b0e7fe0 ]
mount -o remount,rw /system_root
trap 'sync; mount -o remount,ro /system_root' EXIT
cp "$SRC" "$P.portkit-next"
chown 0:0 "$P.portkit-next"
chmod 0644 "$P.portkit-next"
chcon u:object_r:system_file:s0 "$P.portkit-next" || true
ls -lZ "$P.portkit-next" | grep -q u:object_r:system_file:s0
[ "$(sha "$P.portkit-next")" = bf3a703a80136bdf3726089c3e65043f503e5f7cd68fe15d9b93b5df75e78743 ]
mv "$P.portkit-next" "$P"
echo SYSTEMUI_FACE_CONSUMER_INSTALLED
