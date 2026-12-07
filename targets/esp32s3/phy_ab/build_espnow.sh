#!/usr/bin/env bash
# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
# ESP-NOW evidence images for the S3 MAC port-glue fixes (4b: D2 connectionless wake window, D5/D6 TX
# callback registration). apps/espnow-pair built for esp32s3 with connectionless power save
# (CONFIG_APP_ESPNOW_PS), TX power capped at 10 dBm, then relinked with our radio stack per MAC tree:
#
#   build_espnow.sh OUT_DIR NAME=REPO_TREE...
#     retail.bin            the plain S3 build (retail libraries)
#     NAME.bin              build_radio.py --phy --phy-set strong --mac-libs <the tree's MAC, built here>; no --coex:
#                           the app has no Bluetooth, so it links no libcoexist
#     peer-c3.bin           the retail C3 peer: espnow-pair for esp32c3, power save off, TX power capped at 10 dBm
#
# Each REPO_TREE is a checkout of this repository (for example a git archive of the commit before and after a
# fix); its MAC is compiled with this app's esp32s3 IDF flags. Needs ESP-IDF v6.1.1 sourced.
set -euo pipefail
out=$(realpath -m "$1"); shift
repo=$(cd "$(dirname "$0")/../../.." && pwd)
mkdir -p "$out/images"

configure() {   # configure DIR TARGET EXTRA...
    local app=$1 target=$2; shift 2
    rm -rf "$app"; cp -r "$repo/bench/app-ab/apps/espnow-pair" "$app"
    {
        sed '/CONFIG_IDF_TARGET/d' "$repo/bench/app-ab/apps/espnow-pair/sdkconfig.defaults"
        echo "CONFIG_IDF_TARGET=\"$target\""
        echo "CONFIG_ESP_PHY_MAX_WIFI_TX_POWER=10"
        for line in "$@"; do echo "$line"; done
    } > "$app/sdkconfig.defaults"
    ( cd "$app" && idf.py set-target "$target" >/dev/null && idf.py build >"$app.build.log" 2>&1 ) \
        || { tail -30 "$app.build.log"; exit 1; }
    grep -q '^CONFIG_ESP_PHY_MAX_WIFI_TX_POWER=10' "$app/sdkconfig" || { echo "$app: TX power cap missing" >&2; exit 1; }
}

configure "$out/app-s3" esp32s3 "CONFIG_APP_ESPNOW_PS=y"
grep -q '^CONFIG_APP_ESPNOW_PS=y' "$out/app-s3/sdkconfig" || { echo "app-s3: CONFIG_APP_ESPNOW_PS missing" >&2; exit 1; }
cp "$out/app-s3/build/espnow_pair.bin" "$out/images/retail.bin"
mkdir -p "$out/images/s3-boot"
cp "$out/app-s3/build/bootloader/bootloader.bin" "$out/app-s3/build/partition_table/partition-table.bin" "$out/images/s3-boot/"

for spec in "$@"; do
    name=${spec%%=*}; tree=$(realpath "${spec#*=}")
    ( cd "$out/app-s3" && python3 -B "$tree/targets/esp32s3/build_libs.py" "$out/mac-$name" --repo "$tree" \
        --idf-build build -j "${JOBS:-16}" >"$out/build_libs-$name.log" 2>&1 ) || { tail -20 "$out/build_libs-$name.log"; exit 1; }
    python3 -B "$repo/targets/esp32s3/build_radio.py" --relink "$out/app-s3/build" --target espnow_pair \
        --out "$out/radio-$name" --stem "$name" --phy --phy-set strong --mac-libs "$out/mac-$name" \
        >"$out/relink-$name.log" 2>&1 || { tail -20 "$out/relink-$name.log"; exit 1; }
    cp "$out/app-s3/build/espnow_pair_$name.bin" "$out/images/$name.bin"
    cp "$out/radio-$name"/audit-*.json "$out/images/" 2>/dev/null || true
done

configure "$out/app-c3" esp32c3
cp "$out/app-c3/build/espnow_pair.bin" "$out/images/peer-c3.bin"
mkdir -p "$out/images/c3-boot"
cp "$out/app-c3/build/bootloader/bootloader.bin" "$out/app-c3/build/partition_table/partition-table.bin" "$out/images/c3-boot/"
( cd "$out/images" && sha256sum ./*.bin > images.sha256 && cat images.sha256 )
