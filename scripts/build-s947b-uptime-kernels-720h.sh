#!/usr/bin/env bash
set -euo pipefail
src=/home/mkla1111/s9-kernel-s947b-u720h-20261007
root=/home/mkla1111/s9-port-build/port-kit/workspace/custom-s947b-u720h-20261007
exec > >(tee "$root/kernel-build.log") 2>&1
trap 'rc=$?; echo "$rc" > "$root/kernel-build.exit"' EXIT
export LC_ALL=C ARCH=arm64 SUBARCH=arm64 LLVM=1 LLVM_IAS=1
export ANDROID_MAJOR_VERSION=q PLATFORM_VERSION=13.0.0
export KBUILD_BUILD_USER=portkit KBUILD_BUILD_HOST=s947b-custom KALLSYMS_EXTRA_PASS=1
test "$(git -C "$src" rev-parse HEAD)" = 914eabe7b6799ab0eb159360a5f9731dd50d0f1d
test "$(clang --version | head -1)" = 'clang version 22.1.8'
cd "$src"
for model in G965F G965N; do
    out=/home/mkla1111/s9-kernel-out-s947b-u720h-20261007-$model
    test ! -e "$out"
    mkdir "$out"
    if [ "$model" = G965F ]; then
        cp /home/mkla1111/s9-kernel-out-diag2/.config "$out/.config"
    else
        cp /home/mkla1111/s9-kernel-out-fresh-g965n/.config "$out/.config"
    fi
    scripts/config --file "$out/.config" --set-val PORTKIT_BOOT_UPTIME_OFFSET_SECONDS 2592000 \
        --set-str LOCALVERSION "-portkit-S947B-u720h-$model"
    make O="$out" ARCH=arm64 LLVM=1 olddefconfig
    grep -qx 'CONFIG_PORTKIT_BOOT_UPTIME_OFFSET_SECONDS=2592000' "$out/.config"
    ! grep -qx 'CONFIG_KSU=y' "$out/.config"
    ! grep -qx 'CONFIG_ALWAYS_PERMISSIVE=y' "$out/.config"
    make O="$out" ARCH=arm64 LLVM=1 -j40 Image dtb.img
    sha256sum "$out/arch/arm64/boot/Image" "$out/arch/arm64/boot/dtb.img" "$out/.config"
done
