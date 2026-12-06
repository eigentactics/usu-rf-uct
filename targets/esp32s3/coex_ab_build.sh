#!/usr/bin/env bash
# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
# Build the S3 coex-station A/B images: for each BLE mode (adv, scan, none), the retail image and two
# relinks from the same IDF build: ours_coex (our libcoexist) and ours (our libcoexist + pure-C MAC).
#
#   coex_ab_build.sh OUT_DIR SSID PSK_ENV_FILE
#
# PSK_ENV_FILE holds `export C3_AP_PSK=...`. The PSK goes only into a mode-600 sdkconfig fragment,
# never onto a command line. OUT_DIR is created mode 700, because its sdkconfig and images contain the
# PSK (a throwaway one for an isolated test network).
set -euo pipefail
out=$(realpath -m "$1"); ssid=$2; pskfile=$3
repo=$(cd "$(dirname "$0")/../.." && pwd)
source ~/esp/esp-idf/export.sh >/dev/null
umask 077
mkdir -p "$out"
trial=$repo/oracle/xtensa/oracle/evidence/coexist-parity-01/c3-source-trial.json
macs=$out/s3-build

for mode in adv scan none; do
    app=$out/app-$mode
    rm -rf "$app"
    cp -r "$repo/bench/app-ab/apps/coex-station" "$app"
    cp "$repo/targets/esp32c3/baseline/partitions.csv" "$app/partitions.csv"
    upper=$(echo "$mode" | tr a-z A-Z)
    {
        sed 's/CONFIG_IDF_TARGET="esp32c3"/CONFIG_IDF_TARGET="esp32s3"/' "$repo/bench/app-ab/sdkconfig.base"
        sed '/CONFIG_IDF_TARGET/d' "$repo/bench/app-ab/apps/coex-station/sdkconfig.defaults"
        echo "CONFIG_IDF_TARGET=\"esp32s3\""
        echo "CONFIG_APP_BLE_$upper=y"
        echo "CONFIG_APP_WIFI_SSID=\"$ssid\""
        echo "CONFIG_ESP_PHY_MAX_WIFI_TX_POWER=10"
    } > "$app/sdkconfig.defaults"
    ( source "$pskfile"; printf 'CONFIG_APP_WIFI_PASSWORD="%s"\n' "$C3_AP_PSK" ) > "$app/sdkconfig.psk"
    ( cd "$app" && SDKCONFIG_DEFAULTS="sdkconfig.defaults;sdkconfig.psk" idf.py set-target esp32s3 >/dev/null \
        && SDKCONFIG_DEFAULTS="sdkconfig.defaults;sdkconfig.psk" idf.py build >"$out/build-$mode.log" 2>&1 )
    if [[ ! -f $macs/libpp.a ]]; then
        ( cd "$app" && python3 -B "$repo/targets/esp32s3/build_libs.py" "$macs" --idf-build build -j 16 >"$out/build_libs.log" 2>&1 )
    fi
    python3 -B "$repo/targets/esp32s3/build_coex.py" --trial "$trial" --out "$out/coex-$mode" \
        --relink "$app/build" --target coex_station >"$out/relink-coex-$mode.log" 2>&1
    python3 -B "$repo/targets/esp32s3/build_coex.py" --trial "$trial" --out "$out/full-$mode" \
        --relink "$app/build" --target coex_station --mac-libs "$macs" >"$out/relink-full-$mode.log" 2>&1
    python3 -B "$repo/targets/esp32s3/audit_rom_shadow.py" --libs-dir "$macs" "$app/build/coex_station_ours.elf" \
        >"$out/rom-shadow-$mode.log" 2>&1
    mkdir -p "$out/images/$mode"
    cp "$app/build/coex_station.bin" "$out/images/$mode/retail.bin"
    cp "$app/build/coex_station_ours_coex.bin" "$out/images/$mode/ours_coex.bin"
    cp "$app/build/coex_station_ours.bin" "$out/images/$mode/ours.bin"
    cp "$app/build/bootloader/bootloader.bin" "$app/build/partition_table/partition-table.bin" "$out/images/$mode/"
    echo "$mode: $(cd "$out/images/$mode" && sha256sum retail.bin ours_coex.bin ours.bin | awk '{print $2"="substr($1,1,16)}' | tr '\n' ' ')"
done
