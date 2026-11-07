#!/sbin/sh
set -eu
[ -x /sbin/twrp ]
[ "$(getprop ro.product.device)" = star2lte ]
mountpoint -q /vendor
[ "$(sha256sum /vendor/etc/vintf/manifest.xml | cut -d ' ' -f 1)" = 0b9eda4841e15fab4c52a19c23e50e443167ba1a4fa5c839239f71333d57a7a4 ]
[ "$(sha256sum /cache/manifest-with-keymaster3.xml | cut -d ' ' -f 1)" = 401a693508e7acffbf2138a4bea72ae41fc77b0dc4c3685a91dc49d64f90881a ]
SAVE=/cache/portkit-keymaster3-before
[ ! -e "$SAVE" ]
mkdir -m 700 "$SAVE"
cp -p /vendor/etc/vintf/manifest.xml "$SAVE/manifest.xml"
mkdir -p /cache/portkit-keymaster3-files
tar xf /cache/keymaster3-restore.tar -C /cache/portkit-keymaster3-files
for PAIR in \
    bin/hw/android.hardware.keymaster@3.0-service:cda60b4687dc3edc035f312ce6c6b708ceb0320a5f9315c7da47ebe2e864d538 \
    lib64/keymaster3/android.hardware.keymaster@3.0.so:79c66c36a2ca3758db917d5a7de2042c62fcddb72607ebcb82685004941d4326 \
    lib64/hw/android.hardware.keymaster@3.0-impl.so:9a41b1662f4354e7bec328e97466f3cbfc30f51421a3db744bc184b810c11513 \
    lib64/keymaster3/libsoftkeymasterdevice.so:10196d83483c150108486785b14382d07d42dc6626c2e7f440b91d532837ec1f \
    lib64/keymaster3/libkeymaster_messages.so:43ebcd85662e664da1e47b2ca57fc9edbc57085dfd2cbb5ee4aaa949f54e68df \
    lib64/keymaster3/libkeymaster_portable.so:b09668b2330d8c33205931459539764975e90ad6950f5ec3a85466bc54111628 \
    lib64/keymaster3/libpuresoftkeymasterdevice.so:2d36625a8d2d7637c3056c21d0901539a3479272942b493f0edaa349c8771919 \
    lib64/keymaster3/libkeymaster3device.so:e9ac9cd8eae64ac82434710a71cf500bd4a931272d9bdff4acd3ce0e1846ee92 \
    lib64/keymaster3/libskeymaster3device.so:43c2cda77b0cc0532597577744932f9efdd3cb78b20549b4d8fcac3c4e6aaa79 \
    lib64/hw/keystore.mdfpp.so:9f3f1567ccf9a24e00b111b9a08fc885147e497a964f2a0a0729fb6fc423f02b \
    lib64/keymaster3/libkeymaster_helper_vendor.so:b86bf2bb807266530dda3fe489b6ed1575382f24c2c21962f4a7f30011dd3d7f \
    lib64/keymaster3/libMcClient.so:bdda31c5ce4fba8aa87dd65e42cd170e3d1216f04dd4f26d7fe52a7caa8ef71b \
    lib64/keymaster3/libkeymaster2_mdfpp.so:23629fbdd4e828df97a7a2eb549dadf86177652a973ceef80abee85689b1f9ad \
    etc/init/android.hardware.keymaster@3.0-service.rc:fea614e070c3c4a48f4aa3ee9059a9ca779649dc6b16b82cf27f359f454a8f83; do
    REL=${PAIR%:*}
    HASH=${PAIR##*:}
    SOURCE=/cache/portkit-keymaster3-files/$REL
    DEST=/vendor/$REL
    [ "$(sha256sum "$SOURCE" | cut -d ' ' -f 1)" = "$HASH" ]
    if [ -e "$DEST" ]; then
        mkdir -p "$SAVE/$(dirname "$REL")"
        cp -p "$DEST" "$SAVE/$REL"
    else
        printf '%s\n' "$REL" >> "$SAVE/added-files.txt"
    fi
    mkdir -p "$(dirname "$DEST")"
    cp "$SOURCE" "$DEST"
    chown 0:0 "$DEST"
    chmod 0644 "$DEST"
    case "$REL" in
        bin/*) chown 0:2000 "$DEST"; chmod 0755 "$DEST"; LABEL=hal_keymaster_default_exec ;;
        etc/*) LABEL=vendor_configs_file ;;
        *) LABEL=vendor_file ;;
    esac
    chcon -v u:object_r:$LABEL:s0 "$DEST"
    [ "$(sha256sum "$DEST" | cut -d ' ' -f 1)" = "$HASH" ]
done
chmod 0755 /vendor/lib64/keymaster3
chown 0:0 /vendor/lib64/keymaster3
chcon -v u:object_r:vendor_file:s0 /vendor/lib64/keymaster3
cp /cache/manifest-with-keymaster3.xml /vendor/etc/vintf/manifest.xml
chown 0:0 /vendor/etc/vintf/manifest.xml
chmod 0644 /vendor/etc/vintf/manifest.xml
chcon -v u:object_r:vendor_configs_file:s0 /vendor/etc/vintf/manifest.xml
sha256sum /vendor/etc/vintf/manifest.xml
sync
