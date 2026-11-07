#!/sbin/sh
set -eu
B=/dev/block/platform/11120000.ufs/by-name
# Refuse formatting if the preflight contract no longer matches.
/sbin/sh /tmp/portkit-fresh-preflight.sh
for pair in USERDATA:data CACHE:cache HIDDEN:preload OMR:omr; do
    part="${pair%:*}"; label="${pair#*:}"
    if [ "$part" = USERDATA ] && [ -f /tmp/portkit-use-prepared-data ]; then
        [ "$(cat /tmp/portkit-use-prepared-data)" = FRESH_PREPARED_USERDATA_VALIDATED ]
        echo "Freshly formatted userdata staging validated; preserving only installer file."
        continue
    fi
    /sbin/mke2fs -t ext4 -b 4096 -F -L "$label" -O extent,uninit_bg,dir_index,filetype,has_journal,^64bit,^metadata_csum "$B/$part" >"/tmp/portkit-format-$part.log" 2>&1 || {
        cat "/tmp/portkit-format-$part.log"
        exit 1
    }
done
# CP_DEBUG is a raw diagnostics region; it has no filesystem contract.
dd if=/dev/zero of="$B/CP_DEBUG" bs=1048576 count=5
sync
echo FRESH_USERDATA_FORMAT_PASS
