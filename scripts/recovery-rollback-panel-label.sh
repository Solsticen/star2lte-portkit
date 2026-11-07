#!/sbin/sh
set -eu
[ "$(getprop ro.boot.em.model)" = SM-G965F ]
mountpoint -q /vendor
S=/cache/portkit-panel-label-before
sha() { sha256sum "$1" | cut -d ' ' -f 1; }
[ "$(sha "$S/policy-before.bin")" = 4062a455dc27d49aba1b86010ee9c625a95a777bdb4f5ea50bf04d654e0f1829 ]
[ "$(sha "$S/vendor-before.cil")" = e88193da6b16dc55a4a2e4e10d2cfb61ba42a27686a53018891b3ac7bddec94a ]
mount -o remount,rw /vendor
trap 'sync; mount -o remount,ro /vendor' EXIT
cp "$S/policy-before.bin" /vendor/etc/selinux/precompiled_sepolicy
cp "$S/vendor-before.cil" /vendor/etc/selinux/vendor_sepolicy.cil
chown 0:2000 /vendor/etc/selinux/precompiled_sepolicy
chmod 0644 /vendor/etc/selinux/precompiled_sepolicy /vendor/etc/selinux/vendor_sepolicy.cil
chcon u:object_r:vendor_file:s0 /vendor/etc/selinux/precompiled_sepolicy || true
chcon u:object_r:vendor_configs_file:s0 /vendor/etc/selinux/vendor_sepolicy.cil || true
echo PANEL_LABEL_POLICY_ROLLBACK_DONE
