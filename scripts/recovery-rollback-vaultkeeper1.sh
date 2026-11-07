#!/sbin/sh
set -eu
[ -x /sbin/twrp ]
[ "$(getprop ro.product.device)" = star2lte ]
[ "$(getprop ro.boot.em.model)" = SM-G965F ]
mountpoint -q /system_root
mountpoint -q /vendor
SAVE=/cache/portkit-vaultkeeper1-hw-before
STAGE=/cache/portkit-vaultkeeper1-hw-candidate
[ -f "$SAVE/system/lib64/libvkjni.so" ]
[ "$(sha256sum "$SAVE/system/lib64/libvkjni.so" | cut -d ' ' -f 1)" = 05fd591d0bd737e32eb3de9f89abdf7d3e4bd05d8a2225ff5571da2da3a0d8b1 ]
[ "$(sha256sum "/system_root/system/lib64/libvkjni.so" | cut -d ' ' -f 1)" = fbfe31c574e142069f00a6ee5ba27c6b6ad7a5b3f1321f9638e09f9300cd5fb6 ]
[ "$(sha256sum "/system_root/system/lib64/hw/vaultkeeper1/libvkmanager_s9.so" | cut -d ' ' -f 1)" = b5f33151916f1ab27d6bf91cf215c35ed76360df92de4cec2c525b282829a9cf ]
[ "$(sha256sum "/system_root/system/lib64/hw/vaultkeeper1/vendor.samsung.hardware.security.vaultkeeper@1.0.so" | cut -d ' ' -f 1)" = 478a198d3d219f1a60ca52330a7db5700e44567d6a546b81ec90ffc4ab746d9e ]
[ "$(sha256sum "/vendor/bin/vaultkeeperd" | cut -d ' ' -f 1)" = 77ce05ea55236bcc1e7bab03d8b4aa3ecd610c22a2763151df83b3052ebe7c4f ]
[ "$(sha256sum "/vendor/bin/vendor.samsung.hardware.security.vaultkeeper@1.0-service" | cut -d ' ' -f 1)" = 88afb2898954d1aafa074a18875c74cdff1f4a434a9f165752e2de5ef5d122c9 ]
[ "$(sha256sum "/vendor/lib64/vaultkeeper1/libvkmanager_vendor.so" | cut -d ' ' -f 1)" = b0a06ebfa446c9332d5fadfe353471819af4b73e73ceff4acef029176c27cced ]
[ "$(sha256sum "/vendor/lib64/vaultkeeper1/libvkservice.so" | cut -d ' ' -f 1)" = 33636c789ae22f5cd83018d66ce713adc0997ff581c2bd0ae73ac98206a73d27 ]
[ "$(sha256sum "/vendor/lib64/vaultkeeper1/vendor.samsung.hardware.security.vaultkeeper@1.0.so" | cut -d ' ' -f 1)" = 4a3b417d00d52166d3b270ea8dfa5a15a7a2a514daa15c87635cf36065e0112f ]
[ "$(sha256sum "/vendor/lib64/vaultkeeper1/libdsms_vendor.so" | cut -d ' ' -f 1)" = 1931f39bdd9d7eb5b18b1a32b69073f1d887ce8992e8ac0bd145774436b24d47 ]
[ "$(sha256sum "/vendor/lib64/vaultkeeper1/libMcClient.so" | cut -d ' ' -f 1)" = 62517d90aa11d8d80b6038655befa36b6ef4612bc53aee574f87e3fd48ef9e0e ]
[ "$(sha256sum "/vendor/etc/init/vaultkeeper_common.rc" | cut -d ' ' -f 1)" = c011defd64c6e94f8ca19b31dd5e5d38268640cda7992eb800572fd8f5392a4a ]
[ "$(sha256sum "/vendor/etc/vintf/manifest/vaultkeeper_manifest.xml" | cut -d ' ' -f 1)" = c7d9959d8451969ecb1b8fc6f0573d3ee0c7fa0d3e489d3be916b1815bd61a22 ]
mount -o remount,rw /system_root
mount -o remount,rw /vendor
trap 'sync; mount -o remount,ro /system_root; mount -o remount,ro /vendor' EXIT
cp "$SAVE/system/lib64/libvkjni.so" /system_root/system/lib64/libvkjni.so
chmod 0644 /system_root/system/lib64/libvkjni.so
chown 0:0 /system_root/system/lib64/libvkjni.so
chcon -v u:object_r:system_lib_file:s0 /system_root/system/lib64/libvkjni.so
rm "/system_root/system/lib64/hw/vaultkeeper1/libvkmanager_s9.so"
rm "/system_root/system/lib64/hw/vaultkeeper1/vendor.samsung.hardware.security.vaultkeeper@1.0.so"
rm "/vendor/bin/vaultkeeperd"
rm "/vendor/bin/vendor.samsung.hardware.security.vaultkeeper@1.0-service"
rm "/vendor/lib64/vaultkeeper1/libvkmanager_vendor.so"
rm "/vendor/lib64/vaultkeeper1/libvkservice.so"
rm "/vendor/lib64/vaultkeeper1/vendor.samsung.hardware.security.vaultkeeper@1.0.so"
rm "/vendor/lib64/vaultkeeper1/libdsms_vendor.so"
rm "/vendor/lib64/vaultkeeper1/libMcClient.so"
rm "/vendor/etc/init/vaultkeeper_common.rc"
rm "/vendor/etc/vintf/manifest/vaultkeeper_manifest.xml"
rmdir /system_root/system/lib64/hw/vaultkeeper1 /vendor/lib64/vaultkeeper1
echo PORTKIT_VAULTKEEPER1_ROLLED_BACK
