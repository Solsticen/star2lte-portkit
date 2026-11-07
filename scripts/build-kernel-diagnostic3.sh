#!/usr/bin/env bash
set -euo pipefail
SRC=/home/mkla1111/s9-kernel-diagnostic
OUT=/home/mkla1111/s9-kernel-out-diag3
test "$(git -C "$SRC" rev-parse HEAD)" = 914eabe7b6799ab0eb159360a5f9731dd50d0f1d
python3 /home/mkla1111/s9-port-build/port-kit/scripts/prepare-kernel-diag3-bpf.py
mkdir -p "$OUT"
rm -f "$OUT/build.exit"
exec > >(tee -a "$OUT/build.log") 2>&1
trap 'rc=$?; echo "$rc" > "$OUT/build.exit"' EXIT
export LC_ALL=C
date -u
clang --version
export ARCH=arm64 SUBARCH=arm64 LLVM=1 LLVM_IAS=1
export ANDROID_MAJOR_VERSION=q PLATFORM_VERSION=13.0.0
export KBUILD_BUILD_USER=portkit KBUILD_BUILD_HOST=s9-diagnostic
export KALLSYMS_EXTRA_PASS=1
cd "$SRC"
# Same target/config merge as upstream Apollo's G965F target. No interactive
# script or upstream cleanup; all generated objects stay in a separate OUT.
cat arch/arm64/configs/{exynos9810,star2lte,eur,apollo}_defconfig > "$OUT/merged-input.config"
cp "$OUT/merged-input.config" "$OUT/.config"
scripts/config --file "$OUT/.config" \
  --enable MACH_EXYNOS9810_STAR2LTE_EUR_OPEN \
  --disable KSU --disable ALWAYS_PERMISSIVE --disable SECURITY_DEFEX \
  --disable LTO_CLANG --enable LTO_NONE --disable CFI_CLANG \
  --disable THINLTO --disable UNIFIEDLTO \
  --disable LLVM_MLGO_REGISTER --disable LLVM_POLLY --disable LLVM_DFA_JUMP_THREAD \
  --enable RANDOMIZE_BASE --disable LOCALVERSION_AUTO \
  --set-str LOCALVERSION '-portkit-diag3-G965F' \
  --enable EXYNOS_SNAPSHOT --enable SEC_DEBUG --enable SEC_DEBUG_INIT_LOG --enable SEC_DEBUG_LAST_KMSG \
  --enable SEC_DEBUG_RESET_REASON --enable SEC_DEBUG_EXTRA_INFO \
  --enable EXYNOS_SNAPSHOT_REGULATOR --enable EXYNOS_SNAPSHOT_FREQ \
  --enable BPF_STREAM_PARSER --enable BPF_SYSCALL --enable CGROUP_BPF --enable BPF_JIT --enable BPF_JIT_ALWAYS_ON \
  --set-val PANIC_TIMEOUT 15
make O="$OUT" ARCH=arm64 LLVM=1 olddefconfig
grep -E 'CONFIG_(MACH_EXYNOS9810|BPF|CGROUP_BPF|SEC_DEBUG_INIT_LOG|SEC_DEBUG_LAST_KMSG|LTO|CFI|KSU|RANDOMIZE_BASE|SECURITY_DEFEX|LOCALVERSION)' "$OUT/.config"
make O="$OUT" ARCH=arm64 LLVM=1 -j40 Image dtb.img
sha256sum "$OUT/arch/arm64/boot/Image"
date -u
