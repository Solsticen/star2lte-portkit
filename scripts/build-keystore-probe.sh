#!/usr/bin/env bash
set -euo pipefail
KIT=/home/mkla1111/s9-port-build/port-kit
OUT=$KIT/inspect/keystore-probe
mkdir -p "$OUT/classes" "$OUT/dex"
if [ ! -f "$OUT/r8-8.3.37.jar" ]; then
    curl --fail --location --retry 2 https://storage.googleapis.com/r8-releases/raw/8.3.37/r8.jar -o "$OUT/r8-8.3.37.jar"
fi
javac -source 8 -target 8 -d "$OUT/classes" "$KIT/scripts/PortkitKeystoreProbe.java"
java -cp "$OUT/r8-8.3.37.jar" com.android.tools.r8.D8 --min-api 28 --output "$OUT/dex" "$OUT/classes/PortkitKeystoreProbe.class"
(cd "$OUT/dex" && jar cf "$OUT/portkit-keystore-probe.jar" classes.dex)
sha256sum "$OUT/portkit-keystore-probe.jar"
