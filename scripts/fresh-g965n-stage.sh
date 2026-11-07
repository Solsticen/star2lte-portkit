#!/sbin/sh
set -eu
# Must be run before copying the installer. This performs the actual fresh wipe.
/sbin/sh /tmp/portkit-fresh-format.sh
[ ! -e /tmp/portkit-use-prepared-data ]
B=/dev/block/platform/11120000.ufs/by-name
mount -t ext4 "$B/USERDATA" /data
mkdir -p /data/media/0
chown 1023:1023 /data/media /data/media/0
chmod 0770 /data/media /data/media/0
uuid="$(blkid -s UUID -o value "$B/USERDATA")"
[ -n "$uuid" ]
umask 077
echo "PORTKIT_FRESH_G965N_20261007:$uuid" >/data/.portkit-fresh-20261007
chown 0:0 /data/.portkit-fresh-20261007
chmod 600 /data/.portkit-fresh-20261007
sync
echo ACTUAL_FRESH_FORMAT_AND_STAGE_READY
ls -la /data /data/media /data/media/0
