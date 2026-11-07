#!/sbin/sh
set -eu
[ -x /sbin/twrp ]
[ "$(getprop ro.boot.em.model)" = SM-G965F ]
DEST=/system_root/system/lib/native32
MANIFEST=/cache/portkit-omx-egl-before/added-files.tsv
mountpoint -q /system_root
[ "$(sha256sum "$MANIFEST" | cut -d ' ' -f 1)" = f3cd3d7cd871562b57d59c71e73c929e5b1d2dcdedcdf5fafa138153ceb2d472 ]
while IFS='|' read -r NAME HASH; do
    case "$NAME" in */*|..*|"") exit 1 ;; esac
    [ "$(sha256sum "$DEST/$NAME" | cut -d ' ' -f 1)" = "$HASH" ]
done < "$MANIFEST"
[ "$(sha256sum /system_root/system/etc/ld.config.arm.txt | cut -d ' ' -f 1)" = 41c14cf5eb556c3ab8cba39d2a4a5a026218b218357fa8f8eb6b79026a4b1459 ]
[ "$(sha256sum /cache/portkit-omx-egl-before/ld.config.arm.txt | cut -d ' ' -f 1)" = ccd73f8bd61854bae47871a029b8ad1bbf0727726561934b1a555c940f2b4b5a ]
mount -o remount,rw /system_root
trap 'sync; mount -o remount,ro /system_root' EXIT
while IFS='|' read -r NAME HASH; do
    rm "$DEST/$NAME"
done < "$MANIFEST"
cp /cache/portkit-omx-egl-before/ld.config.arm.txt /system_root/system/etc/ld.config.arm.txt
chown 0:0 /system_root/system/etc/ld.config.arm.txt
chmod 0644 /system_root/system/etc/ld.config.arm.txt
chcon u:object_r:system_linker_config_file:s0 /system_root/system/etc/ld.config.arm.txt
echo OMX_EGL_TRIAL_ROLLED_BACK
