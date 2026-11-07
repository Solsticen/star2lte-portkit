#!/usr/bin/env bash
set -euo pipefail
kit=/home/mkla1111/s9-port-build/port-kit
out="$kit/inspect/optional-verity-probe"
mkdir -p "$out/classes" "$out/dex"
javac -source 8 -target 8 -d "$out/classes" "$kit/scripts/PortkitOptionalVerityProbe.java"
java -cp "$kit/inspect/keystore-probe/r8-8.3.37.jar" com.android.tools.r8.D8 --min-api 28 --output "$out/dex" "$out/classes/PortkitOptionalVerityProbe.class"
(cd "$out/dex" && jar cf "$out/optional-verity-probe.jar" classes.dex)
sha256sum "$out/optional-verity-probe.jar"
