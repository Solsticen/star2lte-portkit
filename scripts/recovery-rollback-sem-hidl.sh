#!/sbin/sh
set -eu
[ -x /sbin/twrp ]
[ "$(getprop ro.boot.em.model)" = SM-G965F ]
mountpoint -q /system_root
BASE=/system_root/system/lib64
SAVE=/cache/portkit-sem-hidl-before
SRC=/data/local/tmp/portkit-sem-hidl
FRONT=$BASE/libsec_semAidl.so
PROXY=$BASE/vendor.samsung.hardware.security.sem@1.0.so
sha() { sha256sum "$1" | cut -d ' ' -f 1; }
put() {
 cp "$1" "$2.portkit-sem-next" || return 1
 chown 0:0 "$2.portkit-sem-next" || return 1
 chmod 0644 "$2.portkit-sem-next" || return 1
 chcon u:object_r:system_lib_file:s0 "$2.portkit-sem-next" || true
 ls -lZ "$2.portkit-sem-next" | grep -q '[[:space:]]u:object_r:system_lib_file:s0[[:space:]]' || return 1
 [ "$(sha "$1")" = "$(sha "$2.portkit-sem-next")" ] || return 1
 mv "$2.portkit-sem-next" "$2" || return 1
}

[ "$(sha "$SAVE/libsec_semAidl.so")" = 3cae2aaf5f5d67997883b901e65e0af5af9584dfaa964075d3e2ae6477bc90bd ]
case "$(sha "$FRONT")" in 3cae2aaf5f5d67997883b901e65e0af5af9584dfaa964075d3e2ae6477bc90bd|6a960a0e684daff3c0abdc6f64601c4e201cd9f663969709acc75d87bdda0cc3) ;; *) exit 1 ;; esac
if [ -e "$PROXY" ]; then [ "$(sha "$PROXY")" = e52073ba76b24582417c3e2fe322cd6051bc75f01a391292f70b9d2e53a6a04b ]; fi
mount -o remount,rw /system_root
trap 'sync; mount -o remount,ro /system_root' EXIT
put "$SAVE/libsec_semAidl.so" "$FRONT"
if [ -e "$PROXY" ]; then rm "$PROXY"; fi
[ "$(sha "$FRONT")" = 3cae2aaf5f5d67997883b901e65e0af5af9584dfaa964075d3e2ae6477bc90bd ]
echo SEM_HIDL_CODE_ROLLBACK_COMPLETE
