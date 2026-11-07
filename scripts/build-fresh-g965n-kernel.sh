#!/usr/bin/env bash
set -euo pipefail
src=/home/mkla1111/s9-kernel-diagnostic
out=/home/mkla1111/s9-kernel-out-fresh-g965n
test "$(git -C "$src" rev-parse HEAD)" = 914eabe7b6799ab0eb159360a5f9731dd50d0f1d
if [ ! -d "$out" ]; then
    cp -a --reflink=auto /home/mkla1111/s9-kernel-out-diag2 "$out"
fi
rm -f "$out/build.exit"
exec > >(tee -a "$out/build.log") 2>&1
trap 'rc=$?; echo "$rc" > "$out/build.exit"' EXIT
export LC_ALL=C
export ARCH=arm64 SUBARCH=arm64 LLVM=1 LLVM_IAS=1
export ANDROID_MAJOR_VERSION=q PLATFORM_VERSION=13.0.0
export KBUILD_BUILD_USER=portkit KBUILD_BUILD_HOST=s9-port-build
export KALLSYMS_EXTRA_PASS=1
cd "$src"
cat arch/arm64/configs/{exynos9810,star2lte,kor,apollo}_defconfig > "$out/merged-input.config"
cp "$out/merged-input.config" "$out/.config"
scripts/config --file "$out/.config" \
    --disable MACH_EXYNOS9810_STAR2LTE_EUR_OPEN --enable MACH_EXYNOS9810_STAR2LTE_KOR \
    --disable KSU --disable ALWAYS_PERMISSIVE --disable SECURITY_DEFEX \
    --disable LTO_CLANG --enable LTO_NONE --disable CFI_CLANG \
    --disable THINLTO --disable UNIFIEDLTO \
    --disable LLVM_MLGO_REGISTER --disable LLVM_POLLY --disable LLVM_DFA_JUMP_THREAD \
    --enable RANDOMIZE_BASE --disable LOCALVERSION_AUTO \
    --set-str LOCALVERSION '-portkit-star2lte-G965N' \
    --enable EXYNOS_SNAPSHOT --enable SEC_DEBUG --enable SEC_DEBUG_INIT_LOG --enable SEC_DEBUG_LAST_KMSG \
    --enable SEC_DEBUG_RESET_REASON --enable SEC_DEBUG_EXTRA_INFO \
    --enable EXYNOS_SNAPSHOT_REGULATOR --enable EXYNOS_SNAPSHOT_FREQ \
    --enable BPF_SYSCALL --enable CGROUP_BPF --enable BPF_JIT --enable BPF_JIT_ALWAYS_ON \
    --set-val PANIC_TIMEOUT 15
make O="$out" ARCH=arm64 LLVM=1 olddefconfig
grep -q '^CONFIG_MACH_EXYNOS9810_STAR2LTE_KOR=y$' "$out/.config"
! grep -q '^CONFIG_KSU=y$' "$out/.config"
make O="$out" ARCH=arm64 LLVM=1 -j40 Image dtb.img
sha256sum "$out/arch/arm64/boot/Image" "$out/arch/arm64/boot/dtb.img" "$out/.config"
