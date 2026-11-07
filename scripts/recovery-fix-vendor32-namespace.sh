#!/sbin/sh
set -eu
[ -x /sbin/twrp ]
[ "$(getprop ro.product.device)" = star2lte ]
mountpoint -q /system_root
mountpoint -q /vendor
SYS=/system_root/system
[ "$(sha256sum "$SYS/etc/ld.config.arm.txt" | cut -d ' ' -f 1)" = fc485285731ebf1c4409ed89e6354def00dd4332d6b5e356eeccb89f8934dcf8 ]
[ "$(sha256sum /vendor/lib/vndk/libaudioroute.so | cut -d ' ' -f 1)" = 653e737afe5869728fcb5c39490b3bee59825636dc73cb1a97309ddee2f23b2b ]
cp -p "$SYS/etc/ld.config.arm.txt" /cache/portkit-arm32-bridge-before/ld.config.arm.native32-binder.txt
sed -i 's@namespace.vndk.search.paths = /apex/@namespace.vndk.search.paths = /vendor/lib/vndk:/apex/@g; s@namespace.vndk.permitted.paths = /apex/@namespace.vndk.permitted.paths = /vendor/lib/vndk:/apex/@g' "$SYS/etc/ld.config.arm.txt"
chcon -v u:object_r:system_linker_config_file:s0 "$SYS/etc/ld.config.arm.txt"
XML=/vendor/etc/vintf/manifest/android.hardware.soundtrigger@2.0-star2lte.xml
[ ! -e "$XML" ]
cp /cache/android.hardware.soundtrigger@2.0-star2lte.xml "$XML"
chown 0:0 "$XML"
chmod 0644 "$XML"
chcon -v u:object_r:vendor_configs_file:s0 "$XML"
sha256sum "$SYS/etc/ld.config.arm.txt" "$XML"
sync
