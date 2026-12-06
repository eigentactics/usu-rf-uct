#!/usr/bin/env bash
# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
# Build the round-5 IoT apps (retail and ours each) on a rig host, in parallel.
#   bench/app-ab/build_iot.sh OUT_ROOT [APP...]
# Needs C3_APP_TLS_CA (the host's test CA) and local/app-ab/k6b{,-apsta}.sdkconfig.
set -euo pipefail
root=$1; shift
repo=$(cd "$(dirname "$0")/../.." && pwd)
apps=("$@")
[[ ${#apps[@]} -gt 0 ]] || apps=(https-client mqtt-client ota-client apsta-nat)
pids=()
for app in "${apps[@]}"; do
    layer=$repo/local/app-ab/k6b.sdkconfig
    [[ $app == apsta-nat ]] && layer=$repo/local/app-ab/k6b-apsta.sdkconfig
    mkdir -p "$root/$app"
    ( C3_APP_SDKCONFIG=$layer nice "$repo/bench/app-ab/build.sh" "$repo/bench/app-ab/apps/$app" "$root/$app" \
        > "$root/$app/build-iot.log" 2>&1 && echo "$app ok" || { echo "$app FAILED"; tail -30 "$root/$app/build-iot.log"; } ) &
    pids+=($!)
done
wait "${pids[@]}"
