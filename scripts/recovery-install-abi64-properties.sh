#!/sbin/sh
set -eu
SYS=/mnt/portkit-abi-system
VEN=/mnt/portkit-abi-vendor
BACKUP=/cache/portkit-abi64-properties-before
check() { [ "$(sha256sum "$1" | cut -d ' ' -f 1)" = "$2" ]; }
[ "$(getprop ro.product.device)" = star2lte ]
mountpoint -q "$SYS"
mountpoint -q "$VEN"
check "$SYS/system/build.prop" 1838dedd9449b1634fa550565dd3904ddcd8589370c1db9258d386dbeaee7f80
check "$VEN/build.prop" 931baa0d36e1282fa3e45f64b117c24bf71d3f37797dd4ef150b925f71850ef8
check /cache/portkit-system-build-abi64.prop 4d0e253197706818a26da6330b5d56b512762e45110d0fc57491db1a31251abf
check /cache/portkit-vendor-build-abi64.prop 7cf7c4ee2076b45a22a7f868e2cd7463540b965aa7ec2ccd6120fea9fdb01b89
[ -f "$SYS/system/etc/init/hw/init.zygote64.rc" ]
mkdir -p "$BACKUP"
[ ! -e "$BACKUP/system-build.prop" ]
cp -p "$SYS/system/build.prop" "$BACKUP/system-build.prop"
cp -p "$VEN/build.prop" "$BACKUP/vendor-build.prop"
mount -o remount,rw "$SYS"
mount -o remount,rw "$VEN"
trap 'sync; mount -o remount,ro "$SYS"; mount -o remount,ro "$VEN"' EXIT
cp /cache/portkit-system-build-abi64.prop "$SYS/system/build.prop"
cp /cache/portkit-vendor-build-abi64.prop "$VEN/build.prop"
check "$SYS/system/build.prop" 4d0e253197706818a26da6330b5d56b512762e45110d0fc57491db1a31251abf
check "$VEN/build.prop" 7cf7c4ee2076b45a22a7f868e2cd7463540b965aa7ec2ccd6120fea9fdb01b89
echo 'ARM64 application ABI and Zygote configured; vendor ARM32 compatibility retained'
