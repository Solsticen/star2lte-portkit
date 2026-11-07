#!/sbin/sh
set -eu
ROOT=/cache/portkit-abi32-probe-root
SYS=/mnt/portkit-abi-system
VEN=/mnt/portkit-abi-vendor
VNDK=/mnt/portkit-vndk33
cleanup() {
    for name in proc dev apex/com.android.vndk.v33 vendor system; do
        umount "$ROOT/$name" 2>/dev/null || true
    done
}
trap cleanup EXIT
mountpoint -q "$SYS"
mountpoint -q "$VEN"
mountpoint -q "$VNDK"
mkdir -p "$ROOT/system" "$ROOT/vendor" "$ROOT/apex/com.android.vndk.v33" "$ROOT/dev" "$ROOT/proc"
ln -sf /system/etc "$ROOT/etc"
mount --bind "$SYS/system" "$ROOT/system"
mount --bind "$VEN" "$ROOT/vendor"
mount --bind "$VNDK" "$ROOT/apex/com.android.vndk.v33"
mount --bind /dev "$ROOT/dev"
mount --bind /proc "$ROOT/proc"
# Execute only the vendor cryptographic self-test, never Android init.
chroot "$ROOT" /vendor/bin/boringssl_self_test32
echo 'Vendor ARM32 BoringSSL functional probe passed in recovery; normal SELinux boot remains unverified'
