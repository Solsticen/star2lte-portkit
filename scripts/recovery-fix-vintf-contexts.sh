#!/sbin/sh
set -eu
[ "$(getprop ro.product.device)" = star2lte ]
[ -x /sbin/twrp ]
FC=/system_root/system/etc/selinux/plat_file_contexts
[ -f "$FC" ]
grep -F '/(vendor|system/vendor)/etc/vintf(/.*)?' "$FC" | grep -q 'u:object_r:vendor_configs_file:s0'
LOG=/cache/portkit-vintf-contexts-before.txt
if [ ! -f "$LOG" ]; then
    ls -lZ /vendor/etc/vintf/manifest > "$LOG"
fi
for name in android.hardware.cas@1.2-service.xml android.hardware.dumpstate@1.1-service-lazy.xml android.hardware.wifi.supplicant.xml; do
    path=/vendor/etc/vintf/manifest/$name
    [ -f "$path" ]
    ls -lZ "$path" | grep -qE 'u:object_r:vendor_(file|configs_file):s0'
    before=$(sha256sum "$path" | cut -d ' ' -f 1)
    chcon u:object_r:vendor_configs_file:s0 "$path"
    [ "$(sha256sum "$path" | cut -d ' ' -f 1)" = "$before" ]
    ls -lZ "$path" | grep 'u:object_r:vendor_configs_file:s0'
done
sync
echo 'Three VINTF XML contexts corrected to platform file-context rule'
