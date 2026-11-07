#!/sbin/sh
set -eu
[ "$(getprop ro.boot.em.model)" = SM-G965F ]
mountpoint -q /system_root
P=/system_root/system
SRC=/data/local/tmp/portkit-pf-final2
sha() { sha256sum "$1" | cut -d ' ' -f 1; }
[ "$(sha "$P/etc/permissions/portkit-phonefarm-unsupported.xml")" = 7c097fd995b8e44dcaf105a43b76522d1aa41663cb638fa8da967d8282a5c90f ]
[ "$(sha "$P/etc/portkit/phonefarm-consumers.sh")" = 695190013faa94b8a08a02b391f2633a11970f89eb6b4416ed3dd9a1abd9c8ab ]
[ ! -e "$P/etc/init/portkit-phonefarm-appcheck.rc" ]
[ -d /data/local/tmp/portkit-phonefarm-soak ]
[ ! -L /data/local/tmp/portkit-phonefarm-soak ]
[ ! -e /data/local/tmp/portkit-phonefarm-soak-first ]
echo INCOMPLETE_EASYSETUP_STARTUP_CRASHES > /data/local/tmp/portkit-phonefarm-soak/status.txt
mv /data/local/tmp/portkit-phonefarm-soak /data/local/tmp/portkit-phonefarm-soak-first
mount -o remount,rw /system_root
trap 'sync; mount -o remount,ro /system_root' EXIT
put() {
 cp "$1" "$2"
 chown 0:0 "$2"; chmod 0644 "$2"
 chcon u:object_r:system_file:s0 "$2" || true
 ls -lZ "$2" | grep -q u:object_r:system_file:s0
 [ "$(sha "$1")" = "$(sha "$2")" ]
}
put "$SRC/unsupported.xml" "$P/etc/permissions/portkit-phonefarm-unsupported.xml"
put "$SRC/consumers.sh" "$P/etc/portkit/phonefarm-consumers.sh"
put "$SRC/soak.sh" "$P/etc/portkit/phonefarm-consistency-soak.sh"
put "$SRC/appcheck.rc" "$P/etc/init/portkit-phonefarm-appcheck.rc"
echo PHONEFARM_FINAL2_METADATA_INSTALLED
