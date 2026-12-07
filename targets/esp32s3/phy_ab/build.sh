#!/usr/bin/env bash
# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
# Build the S3 PHY A/B image set: coex-station with the PHY hooks (CONFIG_APP_PHY_HOOKS: HT20,
# boot marks, stored RF calibration, /phy, /txpower, /reboot) and calibration storage on, per BLE
# mode, all relinks from one IDF build per mode (targets/esp32s3/build_radio.py, audit built in):
#   retail          every Espressif blob
#   ours_phy        our libphy, strong ledger entries only
#   ours_phy_all    our libphy, all accepted entries (EXPERIMENTAL / INCLUDES_NON_STRONG_CODE)
#   ours_full       our pure-C MAC + our libcoexist + our libphy (strong)
#   ours_full_all   ours_full with the all-accepted libphy (EXPERIMENTAL)
#   ours_radio      our libphy (strong) + our libcoexist, retail MAC (the reach image of the S3 lane)
#   ours_radio_all  EXPERIMENTAL: the all-accepted libphy + our libcoexist, retail MAC (anomaly attribution)
#   ours_mac        our pure-C MAC only: retail libphy and libcoexist (anomaly attribution)
#   ours_mac_pp     our libpp only, retail libnet80211 and libcore (MAC bisection)
#   ours_mac_net    our libnet80211 + libcore (our libnet80211 build carries libcore's data), retail libpp
#   ours_mac_coex   our MAC + our libcoexist, retail libphy;  ours_mac_phy  our MAC + strong libphy, retail libcoexist
#
#   build.sh OUT_DIR SSID PSK_ENV_FILE [MODE ...]          MODE: none (default), adv, scan
#
# Environment:
#   IMAGES      which images to build (default all five; IMAGES=retail validates a rig)
#   COEX_TRIAL  libcoexist trial (default: none; every body's strong ledger entry, all 97 since 2026-12-06)
#   WIFI_PS     none: the app turns modem sleep off after esp_wifi_start (CONFIG_APP_WIFI_PS_NONE; anomaly attribution)
#   COVERAGE    1: a coverage build for board reach. The app links targets/esp32s3/coverage/s3_coverage.c
#               (wrapping app_main), and our libphy/libcoexist are compiled with -finstrument-functions
#               (build_radio.py --coverage). Coverage images are reach evidence, not replacement images.
#   JOBS        build_libs.py parallelism (default 16)
#
# PSK_ENV_FILE holds `export C3_AP_PSK=...`; the PSK goes only into a mode-600 sdkconfig fragment,
# never onto a command line. OUT_DIR is created mode 700 (its sdkconfig and images contain the PSK).
# A relink whose audit fails stops the build (set -e): its image is never copied.
set -euo pipefail
out=$(realpath -m "$1"); ssid=$2; pskfile=$3; shift 3
modes=("$@"); [[ ${#modes[@]} -gt 0 ]] || modes=(none)
images=${IMAGES:-retail ours_phy ours_phy_all ours_full ours_full_all}
repo=$(cd "$(dirname "$0")/../../.." && pwd)
source ~/esp/esp-idf/export.sh >/dev/null
# build_radio.py reads the app's link command with `ninja -t commands`; without ninja idf.py falls back to
# Makefiles ($RIG_HOST had none: `uv tool install ninja` puts one in ~/.local/bin).
command -v ninja >/dev/null || { echo "build.sh: ninja not on PATH" >&2; exit 1; }
umask 077
mkdir -p "$out"
coex_flag=(--coex); [[ -n ${COEX_TRIAL:-} ]] && coex_flag=(--coex "$COEX_TRIAL")
cov_flag=(); [[ ${COVERAGE:-0} == 1 ]] && cov_flag=(--coverage)
macs=$out/s3-build
want() { [[ " $images " == *" $1 "* ]]; }

for mode in "${modes[@]}"; do
    case $mode in none|adv|scan) ;; *) echo "unknown mode $mode" >&2; exit 2;; esac
    app=$out/app-$mode
    rm -rf "$app"
    cp -r "$repo/bench/app-ab/apps/coex-station" "$app"
    cp "$repo/targets/esp32c3/baseline/partitions.csv" "$app/partitions.csv"
    if [[ ${COVERAGE:-0} == 1 ]]; then
        cp "$repo/targets/esp32s3/coverage/s3_coverage.c" "$app/main/"
        sed -i 's/SRCS "coex_station.c"/SRCS "coex_station.c" "s3_coverage.c"/' "$app/main/CMakeLists.txt"
        grep -q s3_coverage.c "$app/main/CMakeLists.txt" || { echo "COVERAGE: could not add s3_coverage.c" >&2; exit 1; }
        echo 'target_link_libraries(${COMPONENT_LIB} INTERFACE "-Wl,--wrap=app_main")' >> "$app/main/CMakeLists.txt"
    fi
    upper=$(echo "$mode" | tr a-z A-Z)
    {
        sed 's/CONFIG_IDF_TARGET="esp32c3"/CONFIG_IDF_TARGET="esp32s3"/' "$repo/bench/app-ab/sdkconfig.base"
        sed '/CONFIG_IDF_TARGET/d' "$repo/bench/app-ab/apps/coex-station/sdkconfig.defaults"
        echo "CONFIG_IDF_TARGET=\"esp32s3\""
        echo "CONFIG_APP_BLE_$upper=y"
        echo "CONFIG_APP_WIFI_SSID=\"$ssid\""
        echo "CONFIG_ESP_PHY_MAX_WIFI_TX_POWER=10"
        # PHY A/B: the hooks, and calibration storage so the app can read the calibration back.
        # The app erases the stored data before Wi-Fi starts unless the host asked for a partial
        # boot (/phy?next=partial), so the default boot is still a full calibration.
        echo "CONFIG_APP_PHY_HOOKS=y"
        echo "CONFIG_ESP_PHY_CALIBRATION_AND_DATA_STORAGE=y"
        echo "CONFIG_ESP_PHY_RF_CAL_PARTIAL=y"
        if [[ ${WIFI_PS:-} == none ]]; then echo "CONFIG_APP_WIFI_PS_NONE=y"; fi
    } > "$app/sdkconfig.defaults"
    ( source "$pskfile"; printf 'CONFIG_APP_WIFI_PASSWORD="%s"\n' "$C3_AP_PSK" ) > "$app/sdkconfig.psk"
    ( cd "$app" && SDKCONFIG_DEFAULTS="sdkconfig.defaults;sdkconfig.psk" idf.py set-target esp32s3 >/dev/null \
        && SDKCONFIG_DEFAULTS="sdkconfig.defaults;sdkconfig.psk" idf.py build >"$out/build-$mode.log" 2>&1 )
    grep -q '^CONFIG_APP_PHY_HOOKS=y' "$app/sdkconfig" && grep -q '^CONFIG_ESP_PHY_CALIBRATION_AND_DATA_STORAGE=y' "$app/sdkconfig" \
        && grep -q '^CONFIG_IDF_TARGET="esp32s3"' "$app/sdkconfig" || { echo "$mode: sdkconfig lacks the PHY A/B settings" >&2; exit 1; }
    mkdir -p "$out/images/$mode"
    cp "$app/build/coex_station.bin" "$out/images/$mode/retail.bin"
    cp "$app/build/bootloader/bootloader.bin" "$app/build/partition_table/partition-table.bin" "$out/images/$mode/"
    for image in $images; do
        case $image in
            retail) continue;;
            ours_phy) flags=(--phy --phy-set strong);;
            ours_phy_all) flags=(--phy --phy-set all-accepted);;
            ours_full|ours_full_all)
                set_=strong; [[ $image == ours_full_all ]] && set_=all-accepted
                if [[ ! -f $macs/libpp.a ]]; then
                    ( cd "$app" && python3 -B "$repo/targets/esp32s3/build_libs.py" "$macs" --idf-build build \
                        -j "${JOBS:-16}" >"$out/build_libs.log" 2>&1 )
                fi
                flags=(--phy --phy-set "$set_" "${coex_flag[@]}" --mac-libs "$macs");;
            ours_radio) flags=(--phy --phy-set strong "${coex_flag[@]}");;
            ours_radio_all) flags=(--phy --phy-set all-accepted "${coex_flag[@]}");;
            ours_mac_pp|ours_mac_net)
                if [[ ! -f $macs/libpp.a ]]; then
                    ( cd "$app" && python3 -B "$repo/targets/esp32s3/build_libs.py" "$macs" --idf-build build \
                        -j "${JOBS:-16}" >"$out/build_libs.log" 2>&1 )
                fi
                if [[ $image == ours_mac_pp ]]; then archives=libpp.a; else archives=libnet80211.a,libcore.a; fi
                flags=(--mac-libs "$macs" --mac-archives "$archives");;
            ours_mac_coex|ours_mac_phy)
                if [[ ! -f $macs/libpp.a ]]; then
                    ( cd "$app" && python3 -B "$repo/targets/esp32s3/build_libs.py" "$macs" --idf-build build \
                        -j "${JOBS:-16}" >"$out/build_libs.log" 2>&1 )
                fi
                if [[ $image == ours_mac_coex ]]; then flags=(--mac-libs "$macs" "${coex_flag[@]}"); else flags=(--mac-libs "$macs" --phy --phy-set strong); fi;;
            ours_mac)
                if [[ ! -f $macs/libpp.a ]]; then
                    ( cd "$app" && python3 -B "$repo/targets/esp32s3/build_libs.py" "$macs" --idf-build build \
                        -j "${JOBS:-16}" >"$out/build_libs.log" 2>&1 )
                fi
                flags=(--mac-libs "$macs");;
            *) echo "unknown image $image" >&2; exit 2;;
        esac
        python3 -B "$repo/targets/esp32s3/build_radio.py" --relink "$app/build" --target coex_station \
            --out "$out/radio-$mode-$image" --stem "$image" "${flags[@]}" "${cov_flag[@]}" >"$out/relink-$mode-$image.log" 2>&1
        cp "$app/build/coex_station_$image.bin" "$out/images/$mode/$image.bin"
        cp "$out/radio-$mode-$image"/audit-*.json "$out/images/$mode/" 2>/dev/null || true
    done
    ( cd "$out/images/$mode" && sha256sum ./*.bin > images.sha256 )
    echo "$mode: $(cd "$out/images/$mode" && sha256sum $(for i in $images; do echo $i.bin; done) | awk '{print $2"="substr($1,1,16)}' | tr '\n' ' ')"
done
