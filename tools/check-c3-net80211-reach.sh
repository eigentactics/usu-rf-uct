#!/usr/bin/env bash
# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
# Rust libnet80211 reach images: a retail-libnet80211 reference and an entry-traced
# C3_NET80211=rust image with the same workload, configuration and TX cap. Builds and audits both;
# with two arguments, also runs the paired board capture and the Rust caller audit.
#
#   tools/check-c3-net80211-reach.sh                          # build + audit (any build host)
#   tools/check-c3-net80211-reach.sh BOARD_SERIAL_PATH AP_IF  # ... then capture and attribute
#   tools/check-c3-net80211-reach.sh --audit CAPTURE_DIR      # attribute a copied-back capture
#
# Radio: channel C3_SCAN_CHANNEL (default 1, never 11); both images capped at 10 dBm unless
# C3_MAX_TX_POWER_DBM is lower; the AP card is fixed at C3_AP_TX_POWER_DBM (default 0 dBm).
set -euo pipefail
cd "$(dirname "$0")/.."
: "${IDF_PATH:?source the pinned ESP-IDF export.sh first}"
out=${C3_REACH_OUT:-$PWD/local/c3-net80211-reach}
workload=${C3_REACH_WORKLOAD:-c3-rust-reach/paired-open-candidates-10dbm}
channel=${C3_SCAN_CHANNEL:-1}
tx_power=${C3_MAX_TX_POWER_DBM:-10}
ap_power=${C3_AP_TX_POWER_DBM:-0}
[[ $channel != 11 ]] || { echo "channel 11 is reserved (production mesh)" >&2; exit 2; }
[[ $tx_power =~ ^[0-9]+$ && $tx_power -le 10 ]] || { echo "C3 TX cap must be at most 10 dBm" >&2; exit 2; }
ap_ssid=${C3_AP_SSID:-C3-Prime-Rate-Test}
export C3_AP_BSSID=${C3_AP_BSSID:-02:43:33:50:52:01}
probe_ssid=${C3_PROBE_SSID:-C3-Prime-Rate-Probe}

attribute() {
    local capture=$1
    traces=("$capture/retail-serial.log" "$capture/source-serial.log")
    python3 -B tools/verify-scan-profiles.py "${traces[@]}" --json "$capture/scan-profiles.json" > /dev/null
    python3 -B tools/verify-candidate-workloads.py "${traces[@]}" --json "$capture/candidate-workloads.json"
    python3 -B tools/audit_c3_net80211_reach.py "$out/rust" "$capture" --workload "$workload" \
        --json "$capture/link-audit.json"
}
if [[ ${1:-} == --audit ]]; then
    attribute "$2"
    exit 0
fi

common=(-D "C3_SCAN_CHANNEL=$channel" -D "C3_AP_SSID=$ap_ssid" -D "C3_AP_BSSID=$C3_AP_BSSID"
        -D "C3_PROBE_SSID=$probe_ssid" -D C3_AP_PSK= -D C3_PROBE_PSK= -D C3_AP_SECURITY=
        -D C3_LINK_GROUP=ON -D C3_RATE_PROBE=ON -D C3_COVERAGE=ON -D C3_COVERAGE_ARCHIVES=libnet80211.a
        -D C3_EXTRA_WORKLOADS=ON -D C3_CANDIDATE_WORKLOADS=ON -D C3_CANDIDATE2_WORKLOADS=ON
        -D C3_CANDIDATE3_WORKLOADS=OFF -D C3_REACH_WORKLOADS=ON -D C3_SCAN_PROFILES=ON
        -D C3_RATE_HELPERS= -D C3_RUST_HELPERS= -D C3_ARCHIVE_OUT= -D C3_GETTER_PILOT=OFF)
for role in retail rust; do
    build=$out/$role
    mkdir -p "$build"
    # Kconfig keeps an existing sdkconfig's value, so pin the cap before the first configure.
    if [[ -f $build/sdkconfig ]]; then
        sed -i '/^CONFIG_ESP_PHY_MAX_WIFI_TX_POWER=/d' "$build/sdkconfig"
    fi
    echo "CONFIG_ESP_PHY_MAX_WIFI_TX_POWER=$tx_power" >> "$build/sdkconfig"
    if [[ $role == retail ]]; then
        variant=(-D C3_NET80211=retail -D C3_NET80211_TRACE=OFF)
    else
        variant=(-D C3_NET80211=rust -D C3_NET80211_TRACE=ON)
    fi
    idf.py -C targets/esp32c3/baseline -B "$build" -D "SDKCONFIG=$build/sdkconfig" \
        "${common[@]}" "${variant[@]}" build
    grep -qx "CONFIG_ESP_PHY_MAX_WIFI_TX_POWER=$tx_power" "$build/sdkconfig" ||
        { echo "$build/sdkconfig lost the $tx_power dBm cap" >&2; exit 1; }
done
python3 -B tools/audit_c3_net80211.py "$out/rust" --mode rust --json "$out/rust/ownership.json"
python3 -B tools/audit_c3_net80211.py "$out/retail" --mode retail --json "$out/retail/ownership.json"
python3 -B tools/compare_c3_net80211.py --build "retail=$out/retail" --build "rust=$out/rust" \
    --json "$out/comparison.json"
python3 -B tools/placement_audit.py "$out/rust" --json "$out/rust/placement.json"

if [[ $# == 2 ]]; then
    capture=$(mktemp -d "$out/capture-XXXXXXXX")/board
    python3 -B tools/capture-passive-pair.py --port "$1" --interface "$2" \
        --task "Rust libnet80211 reach" --channel "$channel" --security open --ssid "$ap_ssid" \
        --probe-ssid "$probe_ssid" --ap-tx-power "$ap_power" \
        --retail "$out/retail/c3_diagnostic.bin" --source "$out/rust/c3_diagnostic.bin" \
        --restore "${C3_RESTORE_IMAGE:-build/esp32c3_prime.bin}" --output "$capture"
    attribute "$capture"
    echo "Paired capture and Rust caller audit in $capture"
fi
