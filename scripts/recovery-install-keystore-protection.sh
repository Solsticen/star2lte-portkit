#!/sbin/sh
set -eu
[ -x /sbin/twrp ]
[ "$(getprop ro.product.device)" = star2lte ]
mountpoint -q /system_root
SYS=/system_root/system
BEFORE=cf488f219e11d5bf7fbd778157f8b4a7ba918759e41b538d2b185026f17ba34a
AFTER=4dacab1ab03dd19c1498f89de6180234f67ac56fa67d484db0249c94f0977b6f
[ "$(sha256sum "$SYS/framework/services.jar" | cut -d ' ' -f 1)" = "$BEFORE" ]
[ "$(sha256sum /cache/services-keystore-protected.jar | cut -d ' ' -f 1)" = "$AFTER" ]
SAVE=/cache/portkit-keystore-before
[ ! -e "$SAVE" ]
mkdir -m 700 "$SAVE"
cp -p "$SYS/framework/services.jar" "$SAVE/services.jar"
tar -C /data -cf "$SAVE/user-key-state.tar" system/locksettings.db system_de/0/spblob misc/keystore
chmod 600 "$SAVE/user-key-state.tar"
sha256sum "$SAVE/services.jar" "$SAVE/user-key-state.tar" > "$SAVE/SHA256SUMS"
cp /cache/services-keystore-protected.jar "$SYS/framework/services.jar.portkit-new"
chown 0:0 "$SYS/framework/services.jar.portkit-new"
chmod 0644 "$SYS/framework/services.jar.portkit-new"
chcon -v u:object_r:system_file:s0 "$SYS/framework/services.jar.portkit-new"
mv "$SYS/framework/services.jar.portkit-new" "$SYS/framework/services.jar"
[ "$(sha256sum "$SYS/framework/services.jar" | cut -d ' ' -f 1)" = "$AFTER" ]
ls -lZ "$SYS/framework/services.jar"
sync
