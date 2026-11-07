#!/sbin/sh
set -eu
SETTING=/proc/sys/kernel/kptr_restrict
PREVIOUS=$(cat "$SETTING")
restore() {
    sysctl -w "kernel.kptr_restrict=$PREVIOUS" >/dev/null 2>&1 || true
    [ "$(cat "$SETTING")" = "$PREVIOUS" ] || sysctl -w kernel.kptr_restrict=2 >/dev/null
}
trap restore EXIT
sysctl -w kernel.kptr_restrict=0 >/dev/null
grep -E ' (_text|stext|_stext|__primary_switched|kimage_vaddr|kimage_voffset)$' /proc/kallsyms
grep -E 'Kernel code|Kernel data' /proc/iomem
