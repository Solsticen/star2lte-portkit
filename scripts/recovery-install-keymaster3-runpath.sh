#!/sbin/sh
set -eu
[ -x /sbin/twrp ]
[ "$(getprop ro.product.device)" = star2lte ]
mountpoint -q /vendor
SAVE=/cache/portkit-keymaster3-runpath-before
[ ! -e "$SAVE" ]
mkdir -p "$SAVE" /cache/portkit-keymaster3-runpath-files
tar xf /cache/keymaster3-runpath.tar -C /cache/portkit-keymaster3-runpath-files
REL=bin/hw/android.hardware.keymaster@3.0-service
[ "$(sha256sum /vendor/$REL | cut -d " " -f 1)" = cda60b4687dc3edc035f312ce6c6b708ceb0320a5f9315c7da47ebe2e864d538 ]
[ "$(sha256sum /cache/portkit-keymaster3-runpath-files/$REL | cut -d " " -f 1)" = 1ff0db6bb16735fe3fcc9d63aa380e67e2475519a7a75c39d3dac1e072330627 ]
mkdir -p "$SAVE/$(dirname $REL)"
cp -p /vendor/$REL "$SAVE/$REL"
cp /cache/portkit-keymaster3-runpath-files/$REL /vendor/$REL
chown 0:2000 /vendor/$REL
chmod 0755 /vendor/$REL
chcon -v u:object_r:hal_keymaster_default_exec:s0 /vendor/$REL
[ "$(sha256sum /vendor/$REL | cut -d " " -f 1)" = 1ff0db6bb16735fe3fcc9d63aa380e67e2475519a7a75c39d3dac1e072330627 ]
REL=lib64/hw/android.hardware.keymaster@3.0-impl.so
[ "$(sha256sum /vendor/$REL | cut -d " " -f 1)" = 9a41b1662f4354e7bec328e97466f3cbfc30f51421a3db744bc184b810c11513 ]
[ "$(sha256sum /cache/portkit-keymaster3-runpath-files/$REL | cut -d " " -f 1)" = a64c18acf0a8ab4220a00c638144a8fb853fb801305bb0f2a499d3a9acb5f75d ]
mkdir -p "$SAVE/$(dirname $REL)"
cp -p /vendor/$REL "$SAVE/$REL"
cp /cache/portkit-keymaster3-runpath-files/$REL /vendor/$REL
chown 0:0 /vendor/$REL
chmod 0644 /vendor/$REL
chcon -v u:object_r:vendor_file:s0 /vendor/$REL
[ "$(sha256sum /vendor/$REL | cut -d " " -f 1)" = a64c18acf0a8ab4220a00c638144a8fb853fb801305bb0f2a499d3a9acb5f75d ]
REL=lib64/hw/keystore.mdfpp.so
[ "$(sha256sum /vendor/$REL | cut -d " " -f 1)" = 9f3f1567ccf9a24e00b111b9a08fc885147e497a964f2a0a0729fb6fc423f02b ]
[ "$(sha256sum /cache/portkit-keymaster3-runpath-files/$REL | cut -d " " -f 1)" = 3b66fca755d725bdbab7941648a2b10ead140893f9bddc5409d0ff8c443eca7c ]
mkdir -p "$SAVE/$(dirname $REL)"
cp -p /vendor/$REL "$SAVE/$REL"
cp /cache/portkit-keymaster3-runpath-files/$REL /vendor/$REL
chown 0:0 /vendor/$REL
chmod 0644 /vendor/$REL
chcon -v u:object_r:vendor_file:s0 /vendor/$REL
[ "$(sha256sum /vendor/$REL | cut -d " " -f 1)" = 3b66fca755d725bdbab7941648a2b10ead140893f9bddc5409d0ff8c443eca7c ]
REL=lib64/keymaster3/android.hardware.keymaster@3.0.so
[ "$(sha256sum /vendor/$REL | cut -d " " -f 1)" = 79c66c36a2ca3758db917d5a7de2042c62fcddb72607ebcb82685004941d4326 ]
[ "$(sha256sum /cache/portkit-keymaster3-runpath-files/$REL | cut -d " " -f 1)" = c11dc09d0aed7840c404286505ee4d898357b1a0c0b1bc0d916b19966bf352a0 ]
mkdir -p "$SAVE/$(dirname $REL)"
cp -p /vendor/$REL "$SAVE/$REL"
cp /cache/portkit-keymaster3-runpath-files/$REL /vendor/$REL
chown 0:0 /vendor/$REL
chmod 0644 /vendor/$REL
chcon -v u:object_r:vendor_file:s0 /vendor/$REL
[ "$(sha256sum /vendor/$REL | cut -d " " -f 1)" = c11dc09d0aed7840c404286505ee4d898357b1a0c0b1bc0d916b19966bf352a0 ]
REL=lib64/keymaster3/libMcClient.so
[ "$(sha256sum /vendor/$REL | cut -d " " -f 1)" = bdda31c5ce4fba8aa87dd65e42cd170e3d1216f04dd4f26d7fe52a7caa8ef71b ]
[ "$(sha256sum /cache/portkit-keymaster3-runpath-files/$REL | cut -d " " -f 1)" = 0788d70bb6fa24c47bd0d529297755c39ecc8ff253556e01d4b5036b23bf8541 ]
mkdir -p "$SAVE/$(dirname $REL)"
cp -p /vendor/$REL "$SAVE/$REL"
cp /cache/portkit-keymaster3-runpath-files/$REL /vendor/$REL
chown 0:0 /vendor/$REL
chmod 0644 /vendor/$REL
chcon -v u:object_r:vendor_file:s0 /vendor/$REL
[ "$(sha256sum /vendor/$REL | cut -d " " -f 1)" = 0788d70bb6fa24c47bd0d529297755c39ecc8ff253556e01d4b5036b23bf8541 ]
REL=lib64/keymaster3/libkeymaster2_mdfpp.so
[ "$(sha256sum /vendor/$REL | cut -d " " -f 1)" = 23629fbdd4e828df97a7a2eb549dadf86177652a973ceef80abee85689b1f9ad ]
[ "$(sha256sum /cache/portkit-keymaster3-runpath-files/$REL | cut -d " " -f 1)" = c550c350f6b1bc718baf5f8325a4d248fa76675330e3594d8e519ce1c8047a51 ]
mkdir -p "$SAVE/$(dirname $REL)"
cp -p /vendor/$REL "$SAVE/$REL"
cp /cache/portkit-keymaster3-runpath-files/$REL /vendor/$REL
chown 0:0 /vendor/$REL
chmod 0644 /vendor/$REL
chcon -v u:object_r:vendor_file:s0 /vendor/$REL
[ "$(sha256sum /vendor/$REL | cut -d " " -f 1)" = c550c350f6b1bc718baf5f8325a4d248fa76675330e3594d8e519ce1c8047a51 ]
REL=lib64/keymaster3/libkeymaster3device.so
[ "$(sha256sum /vendor/$REL | cut -d " " -f 1)" = e9ac9cd8eae64ac82434710a71cf500bd4a931272d9bdff4acd3ce0e1846ee92 ]
[ "$(sha256sum /cache/portkit-keymaster3-runpath-files/$REL | cut -d " " -f 1)" = cb6b826a7a96dd75188cf78642735bb18b8397b022c35fa68eebf85d905f8179 ]
mkdir -p "$SAVE/$(dirname $REL)"
cp -p /vendor/$REL "$SAVE/$REL"
cp /cache/portkit-keymaster3-runpath-files/$REL /vendor/$REL
chown 0:0 /vendor/$REL
chmod 0644 /vendor/$REL
chcon -v u:object_r:vendor_file:s0 /vendor/$REL
[ "$(sha256sum /vendor/$REL | cut -d " " -f 1)" = cb6b826a7a96dd75188cf78642735bb18b8397b022c35fa68eebf85d905f8179 ]
REL=lib64/keymaster3/libkeymaster_helper_vendor.so
[ "$(sha256sum /vendor/$REL | cut -d " " -f 1)" = b86bf2bb807266530dda3fe489b6ed1575382f24c2c21962f4a7f30011dd3d7f ]
[ "$(sha256sum /cache/portkit-keymaster3-runpath-files/$REL | cut -d " " -f 1)" = d9bc43b83a9d17d4188f6f7d4d6f577a33cc75ec273235014fded89c2d2c9afd ]
mkdir -p "$SAVE/$(dirname $REL)"
cp -p /vendor/$REL "$SAVE/$REL"
cp /cache/portkit-keymaster3-runpath-files/$REL /vendor/$REL
chown 0:0 /vendor/$REL
chmod 0644 /vendor/$REL
chcon -v u:object_r:vendor_file:s0 /vendor/$REL
[ "$(sha256sum /vendor/$REL | cut -d " " -f 1)" = d9bc43b83a9d17d4188f6f7d4d6f577a33cc75ec273235014fded89c2d2c9afd ]
REL=lib64/keymaster3/libkeymaster_messages.so
[ "$(sha256sum /vendor/$REL | cut -d " " -f 1)" = 43ebcd85662e664da1e47b2ca57fc9edbc57085dfd2cbb5ee4aaa949f54e68df ]
[ "$(sha256sum /cache/portkit-keymaster3-runpath-files/$REL | cut -d " " -f 1)" = 2aa01da42712cd44c24cdaf23c41125eab4e3399272ec86c93289054314772fe ]
mkdir -p "$SAVE/$(dirname $REL)"
cp -p /vendor/$REL "$SAVE/$REL"
cp /cache/portkit-keymaster3-runpath-files/$REL /vendor/$REL
chown 0:0 /vendor/$REL
chmod 0644 /vendor/$REL
chcon -v u:object_r:vendor_file:s0 /vendor/$REL
[ "$(sha256sum /vendor/$REL | cut -d " " -f 1)" = 2aa01da42712cd44c24cdaf23c41125eab4e3399272ec86c93289054314772fe ]
REL=lib64/keymaster3/libkeymaster_portable.so
[ "$(sha256sum /vendor/$REL | cut -d " " -f 1)" = b09668b2330d8c33205931459539764975e90ad6950f5ec3a85466bc54111628 ]
[ "$(sha256sum /cache/portkit-keymaster3-runpath-files/$REL | cut -d " " -f 1)" = e6197db76c7f1d288fef1aaf6c86a475dac34ff097979710c987bac06810dc3e ]
mkdir -p "$SAVE/$(dirname $REL)"
cp -p /vendor/$REL "$SAVE/$REL"
cp /cache/portkit-keymaster3-runpath-files/$REL /vendor/$REL
chown 0:0 /vendor/$REL
chmod 0644 /vendor/$REL
chcon -v u:object_r:vendor_file:s0 /vendor/$REL
[ "$(sha256sum /vendor/$REL | cut -d " " -f 1)" = e6197db76c7f1d288fef1aaf6c86a475dac34ff097979710c987bac06810dc3e ]
REL=lib64/keymaster3/libpuresoftkeymasterdevice.so
[ "$(sha256sum /vendor/$REL | cut -d " " -f 1)" = 2d36625a8d2d7637c3056c21d0901539a3479272942b493f0edaa349c8771919 ]
[ "$(sha256sum /cache/portkit-keymaster3-runpath-files/$REL | cut -d " " -f 1)" = 05936083515afdc8213d669358c0f51e469ddc6d31f0081f4990a93a9599f8ed ]
mkdir -p "$SAVE/$(dirname $REL)"
cp -p /vendor/$REL "$SAVE/$REL"
cp /cache/portkit-keymaster3-runpath-files/$REL /vendor/$REL
chown 0:0 /vendor/$REL
chmod 0644 /vendor/$REL
chcon -v u:object_r:vendor_file:s0 /vendor/$REL
[ "$(sha256sum /vendor/$REL | cut -d " " -f 1)" = 05936083515afdc8213d669358c0f51e469ddc6d31f0081f4990a93a9599f8ed ]
REL=lib64/keymaster3/libskeymaster3device.so
[ "$(sha256sum /vendor/$REL | cut -d " " -f 1)" = 43c2cda77b0cc0532597577744932f9efdd3cb78b20549b4d8fcac3c4e6aaa79 ]
[ "$(sha256sum /cache/portkit-keymaster3-runpath-files/$REL | cut -d " " -f 1)" = 7fbf0f4006b7bc747a5d6c1ac215f6ed0100d702fe73db399e7ca85680066bdf ]
mkdir -p "$SAVE/$(dirname $REL)"
cp -p /vendor/$REL "$SAVE/$REL"
cp /cache/portkit-keymaster3-runpath-files/$REL /vendor/$REL
chown 0:0 /vendor/$REL
chmod 0644 /vendor/$REL
chcon -v u:object_r:vendor_file:s0 /vendor/$REL
[ "$(sha256sum /vendor/$REL | cut -d " " -f 1)" = 7fbf0f4006b7bc747a5d6c1ac215f6ed0100d702fe73db399e7ca85680066bdf ]
REL=lib64/keymaster3/libsoftkeymasterdevice.so
[ "$(sha256sum /vendor/$REL | cut -d " " -f 1)" = 10196d83483c150108486785b14382d07d42dc6626c2e7f440b91d532837ec1f ]
[ "$(sha256sum /cache/portkit-keymaster3-runpath-files/$REL | cut -d " " -f 1)" = a64bd2f986e79d3aaf2a6856bf8c94b3d8ef05279026cd8ed7d616a88926a406 ]
mkdir -p "$SAVE/$(dirname $REL)"
cp -p /vendor/$REL "$SAVE/$REL"
cp /cache/portkit-keymaster3-runpath-files/$REL /vendor/$REL
chown 0:0 /vendor/$REL
chmod 0644 /vendor/$REL
chcon -v u:object_r:vendor_file:s0 /vendor/$REL
[ "$(sha256sum /vendor/$REL | cut -d " " -f 1)" = a64bd2f986e79d3aaf2a6856bf8c94b3d8ef05279026cd8ed7d616a88926a406 ]
cp -p /vendor/etc/init/android.hardware.keymaster@3.0-service.rc "$SAVE/keymaster3.rc"
sed -i /LD_LIBRARY_PATH/d /vendor/etc/init/android.hardware.keymaster@3.0-service.rc
chcon -v u:object_r:vendor_configs_file:s0 /vendor/etc/init/android.hardware.keymaster@3.0-service.rc
sync
echo KEYMASTER3_RUNPATH_INSTALLED
