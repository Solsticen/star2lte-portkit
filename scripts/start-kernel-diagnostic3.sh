#!/usr/bin/env bash
set -euo pipefail
OLD=/home/mkla1111/s9-kernel-out-diag2
NEW=/home/mkla1111/s9-kernel-out-diag3
if [ ! -d "$NEW" ]; then
    cp -a --reflink=auto "$OLD" "$NEW"
fi
exec bash /home/mkla1111/build-kernel-diagnostic3.sh
