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

[ "$(sha "$FRONT")" = 3cae2aaf5f5d67997883b901e65e0af5af9584dfaa964075d3e2ae6477bc90bd ]
[ ! -e "$PROXY" ] && [ ! -L "$PROXY" ]
[ "$(sha "$SRC/libsec_semAidl.so")" = 6a960a0e684daff3c0abdc6f64601c4e201cd9f663969709acc75d87bdda0cc3 ]
[ "$(sha "$SRC/vendor.samsung.hardware.security.sem@1.0.so")" = e52073ba76b24582417c3e2fe322cd6051bc75f01a391292f70b9d2e53a6a04b ]
if [ "${1:-}" = --check ]; then echo SEM_HIDL_PRECHECK_PASS; exit 0; fi
mkdir -p "$SAVE"
chmod 0700 "$SAVE"
[ -e "$SAVE/libsec_semAidl.so" ] || cp "$FRONT" "$SAVE/libsec_semAidl.so"
[ "$(sha "$SAVE/libsec_semAidl.so")" = 3cae2aaf5f5d67997883b901e65e0af5af9584dfaa964075d3e2ae6477bc90bd ]
done_ok=0
finish() {
 result=$?
 trap - EXIT
 set +e
 if [ "$done_ok" != 1 ]; then
  put "$SAVE/libsec_semAidl.so" "$FRONT" || result=1
  if [ -e "$PROXY" ]; then
   if [ "$(sha "$PROXY")" = e52073ba76b24582417c3e2fe322cd6051bc75f01a391292f70b9d2e53a6a04b ]; then rm "$PROXY" || result=1; else result=1; fi
  fi
 fi
 sync
 mount -o remount,ro /system_root || result=1
 exit "$result"
}
mount -o remount,rw /system_root
trap finish EXIT
put "$SRC/vendor.samsung.hardware.security.sem@1.0.so" "$PROXY"
put "$SRC/libsec_semAidl.so" "$FRONT"
[ "$(sha "$FRONT")" = 6a960a0e684daff3c0abdc6f64601c4e201cd9f663969709acc75d87bdda0cc3 ]
[ "$(sha "$PROXY")" = e52073ba76b24582417c3e2fe322cd6051bc75f01a391292f70b9d2e53a6a04b ]
done_ok=1
echo SEM_HIDL_FRONTEND_INSTALLED_RUNTIME_PENDING
