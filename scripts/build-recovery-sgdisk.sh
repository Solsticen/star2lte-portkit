#!/usr/bin/env bash
set -euo pipefail
R=/home/mkla1111/s9-port-build/port-kit/workspace/universal-fn
mkdir -p "$R/tool-source"
sudo -n pacman -S --needed --noconfirm aarch64-linux-gnu-gcc
cd "$R/tool-source"
if [ ! -f gptfdisk-1.0.10.tar.gz ]; then
    curl --fail --location --retry 2 https://sources.openwrt.org/gptfdisk-1.0.10.tar.gz -o gptfdisk-1.0.10.tar.gz
fi
printf '%s\n' '2abed61bc6d2b9ec498973c0440b8b804b7a72d7144069b5a9209b2ad693a282  gptfdisk-1.0.10.tar.gz' | sha256sum -c -
if [ ! -d gptfdisk-1.0.10 ]; then tar -xzf gptfdisk-1.0.10.tar.gz; fi
fetch() {
    name="$1"; expected="$2"; url="$3"
    if [ ! -f "$name" ]; then curl --fail --location --retry 2 "$url" -o "$name"; fi
    printf '%s  %s\n' "$expected" "$name" | sha256sum -c -
}
fetch popt-1.19.tar.gz c25a4838fc8e4c1c8aacb8bd620edb3084a3d63bf8987fdad3ca2758c63240f9 https://sources.openwrt.org/popt-1.19.tar.gz
fetch util-linux-2.40.2.tar.xz d78b37a66f5922d70edf3bdfb01a6b33d34ed3c3cafd6628203b2a2b67c8e8b3 https://www.kernel.org/pub/linux/utils/util-linux/v2.40/util-linux-2.40.2.tar.xz
if [ ! -d popt-1.19 ]; then tar -xzf popt-1.19.tar.gz; fi
if [ ! -d util-linux-2.40.2 ]; then tar -xJf util-linux-2.40.2.tar.xz; fi
prefix="$R/tool-source/aarch64"
export CC=aarch64-linux-gnu-gcc CXX=aarch64-linux-gnu-g++ AR=aarch64-linux-gnu-ar RANLIB=aarch64-linux-gnu-ranlib
export PKG_CONFIG_LIBDIR="$prefix/lib/pkgconfig"
cd "$R/tool-source/popt-1.19"
./configure --host=aarch64-linux-gnu --build=x86_64-linux-gnu --prefix="$prefix" --disable-shared --enable-static --disable-nls >configure-portkit.log 2>&1
make -j8 >build-portkit.log 2>&1
make install >install-portkit.log 2>&1
cd "$R/tool-source/util-linux-2.40.2"
./configure --host=aarch64-linux-gnu --build=x86_64-linux-gnu --prefix="$prefix" --disable-all-programs --enable-libuuid --disable-shared --enable-static --without-python --disable-nls >configure-portkit.log 2>&1
make -j8 libuuid.la >build-portkit.log 2>&1
install -Dm644 .libs/libuuid.a "$prefix/lib/libuuid.a"
install -Dm644 libuuid/src/uuid.h "$prefix/include/uuid/uuid.h"
cd "$R/tool-source/gptfdisk-1.0.10"
make -j8 TARGET=linux CXX="$CXX" STRIP=aarch64-linux-gnu-strip \
    CXXFLAGS="-O2 -Wall -D_FILE_OFFSET_BITS=64 -I$prefix/include" \
    LDFLAGS="-static -L$prefix/lib" sgdisk >build-portkit.log 2>&1
mkdir -p "$R/out/bootstrap"
cp sgdisk "$R/out/bootstrap/sgdisk-static"
aarch64-linux-gnu-strip "$R/out/bootstrap/sgdisk-static"
file "$R/out/bootstrap/sgdisk-static"
readelf -l "$R/out/bootstrap/sgdisk-static" | grep INTERP && exit 1 || true
sha256sum "$R/out/bootstrap/sgdisk-static"
echo STATIC_RECOVERY_SGDISK_READY
