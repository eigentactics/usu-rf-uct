#!/usr/bin/env bash
# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
# Build the round-6 CoAP node (retail and ours each) for one rig, in its variants, in parallel.
#   bench/app-ab/build_coap.sh OUT_ROOT RIG [VARIANT...]
# Variants: server (power save at the default, min modem), server-psnone (power save off),
# client (CONFIG_APP_COAP_CLIENT=y), client-psnone. Needs local/app-ab/RIG-coap.sdkconfig
# (CONFIG_APP_WIFI_SSID/PASSWORD from the rig, CONFIG_ESP_PHY_MAX_WIFI_TX_POWER=10).
set -euo pipefail
root=$1 rig=$2; shift 2
repo=$(cd "$(dirname "$0")/../.." && pwd)
variants=("$@")
[[ ${#variants[@]} -gt 0 ]] || variants=(server server-psnone client)
base=$repo/local/app-ab/$rig-coap.sdkconfig
[[ -f $base ]] || { echo "no $base" >&2; exit 2; }
pids=()
for v in "${variants[@]}"; do
    out=$root/$rig-$v
    mkdir -p "$out"
    layer=$out/layer.sdkconfig
    cp "$base" "$layer.new"
    [[ $v == *psnone* ]] && echo "CONFIG_APP_WIFI_PS_NONE=y" >> "$layer.new"
    [[ $v == client* ]] && echo "CONFIG_APP_COAP_CLIENT=y" >> "$layer.new"
    cmp -s "$layer.new" "$layer" && rm "$layer.new" || mv "$layer.new" "$layer"
    ( C3_APP_SDKCONFIG=$layer nice "$repo/bench/app-ab/build.sh" "$repo/bench/app-ab/apps/coap-node" "$out" \
        > "$out/build-coap.log" 2>&1 && echo "$rig-$v ok" || { echo "$rig-$v FAILED"; tail -30 "$out/build-coap.log"; } ) &
    pids+=($!)
done
wait "${pids[@]}"
