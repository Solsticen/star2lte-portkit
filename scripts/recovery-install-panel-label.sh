#!/sbin/sh
set -eu
[ "$(getprop ro.boot.em.model)" = SM-G965F ]
mountpoint -q /vendor
S=/data/local/tmp/portkit-panel-label
SAVE=/cache/portkit-panel-label-before
sha() { sha256sum "$1" | cut -d ' ' -f 1; }
[ "$(sha /vendor/etc/selinux/precompiled_sepolicy)" = 4062a455dc27d49aba1b86010ee9c625a95a777bdb4f5ea50bf04d654e0f1829 ]
[ "$(sha /vendor/etc/selinux/vendor_sepolicy.cil)" = e88193da6b16dc55a4a2e4e10d2cfb61ba42a27686a53018891b3ac7bddec94a ]
[ "$(sha "$S/policy-label.bin")" = ce3e744985f5b89d00e1ae3e98c82600c5515a1704ccc83f7f95d91fe47c1472 ]
[ "$(sha "$S/vendor-label.cil")" = df212c39802599382cc5e611aa3b76fc0c700e68b59a7b8be2b060b50f6aec9f ]
mkdir -p "$SAVE"; chmod 0700 "$SAVE"
cp /vendor/etc/selinux/precompiled_sepolicy "$SAVE/policy-before.bin"
cp /vendor/etc/selinux/vendor_sepolicy.cil "$SAVE/vendor-before.cil"
mount -o remount,rw /vendor
trap 'sync; mount -o remount,ro /vendor' EXIT
cp "$S/policy-label.bin" /vendor/etc/selinux/precompiled_sepolicy
chown 0:2000 /vendor/etc/selinux/precompiled_sepolicy
chmod 0644 /vendor/etc/selinux/precompiled_sepolicy
chcon u:object_r:vendor_file:s0 /vendor/etc/selinux/precompiled_sepolicy || true
cp "$S/vendor-label.cil" /vendor/etc/selinux/vendor_sepolicy.cil
chown 0:0 /vendor/etc/selinux/vendor_sepolicy.cil
chmod 0644 /vendor/etc/selinux/vendor_sepolicy.cil
chcon u:object_r:vendor_configs_file:s0 /vendor/etc/selinux/vendor_sepolicy.cil || true
[ "$(sha /vendor/etc/selinux/precompiled_sepolicy)" = ce3e744985f5b89d00e1ae3e98c82600c5515a1704ccc83f7f95d91fe47c1472 ]
[ "$(sha /vendor/etc/selinux/vendor_sepolicy.cil)" = df212c39802599382cc5e611aa3b76fc0c700e68b59a7b8be2b060b50f6aec9f ]
[ ! -e /data/local/tmp/portkit-phonefarm-soak-before-panel-label ]
[ ! -L /data/local/tmp/portkit-phonefarm-soak ]
echo CAPTURE_15MIN_COMPLETE_BEFORE_PANEL_LABEL > /data/local/tmp/portkit-phonefarm-soak/status.txt
mv /data/local/tmp/portkit-phonefarm-soak /data/local/tmp/portkit-phonefarm-soak-before-panel-label
echo PANEL_LABEL_ONLY_POLICY_INSTALLED
