#!/sbin/sh
set -eu
[ "$(getprop ro.boot.em.model)" = SM-G965F ]
mountpoint -q /system_root
SRC=/data/local/tmp/portkit-pf-final
SAVE=/cache/portkit-phonefarm-before
CODE=/data/local/tmp/portkit-phonefarm-code-before
sha() { sha256sum "$1" | cut -d ' ' -f 1; }
[ "$(sha "/system_root/system/build.prop")" = cbfa2bd91b6d868be8b1e441a0fbef8d263450c3c8077e82c11804bd12060584 ]
[ "$(sha "$SRC/system__build.prop")" = 37c79f294600b89720c807eb4a49f26267dc2fecaa51c6605155763aa8d8f556 ]
[ "$(sha "/system_root/system/etc/portkit/phonefarm-consumers.sh")" = 0788f5a7a9c1bec60e9d0888f846b402d086f2f03d8c1c8a4abb9bad70397329 ]
[ "$(sha "$SRC/system__etc__portkit__phonefarm-consumers.sh")" = 695190013faa94b8a08a02b391f2633a11970f89eb6b4416ed3dd9a1abd9c8ab ]
[ "$(sha "/system_root/product/etc/build.prop")" = 7601f16cd0a8fd1989efb1d1969a804cdd688570869ae418acfac1768a3c4984 ]
[ "$(sha "$SRC/product__etc__build.prop")" = ec1fd14fef22ca33ea3d899e09b0bffcd882d8e3366e778a0581d7349bb4da1e ]
[ "$(sha "/system_root/system/system_ext/etc/build.prop")" = d69bdb77858c94e1f279dc3d0af8b1ee42ef9a19f40230ab302ab90c304aa16f ]
[ "$(sha "$SRC/system__system_ext__etc__build.prop")" = 8878d8d5a8f8182fd5b9a0d5e0c7d84f5dc03ebb4553c00255f9cdf04ff9d06b ]
[ "$(sha "/system_root/system/etc/floating_feature.xml")" = e86a89afc6dad130f45705b1a70c83d5e03194f56ad4196700b08041985985f1 ]
[ "$(sha "$SRC/system__etc__floating_feature.xml")" = 0ed9a71cfdd50bd527fc4cac2d7fc70d78c2b943fd17e6a906b865ec6ef3057c ]
[ "$(sha "/system_root/system/framework/services.jar")" = 76ab39d967a4952314a37dcea8339efb1d1c9fda06977e8eb3f7156f04caac68 ]
[ "$(sha "$SRC/system__framework__services.jar")" = 6fe303fdf368cbb9a1f307863c037338da5a7ee12bc4a31b4905cba1116aa6e4 ]
[ "$(sha /data/system/job/jobs_1000.xml)" = 30a11dd6cf7a036da2a61d62c3d326bcf90a7d640bb9df1a44677a56611cd5e2 ]
[ "$(sha "$SRC/jobs-final.abx")" = 06f16391ccbab856d5e338b1002152e6797867adf5329cfb54cc1178768cd804 ]
[ "$(sha /data/system/packages.xml)" = ed798e0454481c4473986b4f16ce8da310722a5471f6ffe3d62125c0ceaf5e9a ]
[ ! -e /system_root/system/etc/init/portkit-phonefarm-soak.rc ]
mkdir -p "$CODE"; chmod 0700 "$CODE"
[ -e "$CODE/services-before.jar" ] || cp /system_root/system/framework/services.jar "$CODE/services-before.jar"
[ "$(sha "$CODE/services-before.jar")" = 76ab39d967a4952314a37dcea8339efb1d1c9fda06977e8eb3f7156f04caac68 ]
[ -e "$SAVE/system__etc__floating_feature.xml" ] || cp /system_root/system/etc/floating_feature.xml "$SAVE/system__etc__floating_feature.xml"
[ -e "$SAVE/jobs_1000-before.abx" ] || cp /data/system/job/jobs_1000.xml "$SAVE/jobs_1000-before.abx"
mount -o remount,rw /system_root
trap 'sync; mount -o remount,ro /system_root' EXIT
put() {
 cp "$1" "$2.portkit-pf-next"
 chown 0:0 "$2.portkit-pf-next"; chmod 0644 "$2.portkit-pf-next"
 chcon u:object_r:system_file:s0 "$2.portkit-pf-next" || true
 ls -lZ "$2.portkit-pf-next" | grep -q u:object_r:system_file:s0
 [ "$(sha "$1")" = "$(sha "$2.portkit-pf-next")" ]
 mv "$2.portkit-pf-next" "$2"
}
put "$SRC/system__build.prop" "/system_root/system/build.prop"
put "$SRC/system__etc__portkit__phonefarm-consumers.sh" "/system_root/system/etc/portkit/phonefarm-consumers.sh"
put "$SRC/product__etc__build.prop" "/system_root/product/etc/build.prop"
put "$SRC/system__system_ext__etc__build.prop" "/system_root/system/system_ext/etc/build.prop"
put "$SRC/system__etc__floating_feature.xml" "/system_root/system/etc/floating_feature.xml"
put "$SRC/system__framework__services.jar" "/system_root/system/framework/services.jar"
put "$SRC/phonefarm-consistency-soak.sh" /system_root/system/etc/portkit/phonefarm-consistency-soak.sh
put "$SRC/temporary-soak.rc" /system_root/system/etc/init/portkit-phonefarm-soak.rc
if [ -e /system_root/system/etc/init/portkit-phonefarm-appcheck.rc ]; then
 [ "$(sha /system_root/system/etc/init/portkit-phonefarm-appcheck.rc)" = 7dcf5cffb194717dfeea424d46b121ffacd09248432122fd21d5f27e388fcf5a ]
 rm /system_root/system/etc/init/portkit-phonefarm-appcheck.rc
fi
cp "$SRC/jobs-final.abx" /data/system/job/jobs_1000.xml.portkit-pf-next
chown 1000:1000 /data/system/job/jobs_1000.xml.portkit-pf-next
chmod 0600 /data/system/job/jobs_1000.xml.portkit-pf-next
chcon u:object_r:system_data_file:s0 /data/system/job/jobs_1000.xml.portkit-pf-next || true
ls -lZ /data/system/job/jobs_1000.xml.portkit-pf-next | grep -q u:object_r:system_data_file:s0
[ "$(sha "$SRC/jobs-final.abx")" = "$(sha /data/system/job/jobs_1000.xml.portkit-pf-next)" ]
mv /data/system/job/jobs_1000.xml.portkit-pf-next /data/system/job/jobs_1000.xml
echo PHONEFARM_FINAL_TRIAL_INSTALLED_SOAK_PENDING
