#!/usr/bin/env bash
# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
# Archive-out milestone builds (fixtures/archive-out-*): build each workload image twice in the
# same tree and build directories: "base" is the image with ARCHIVES linked (C3_ARCHIVE_IN=ARCHIVES,
# so an archive already marked 'out' comes back for the comparison; every other 'out' archive stays
# out), and "out" adds C3_ARCHIVE_OUT=ARCHIVES. Then prove the out image links nothing from those archives
# (blob_bytes.py --require-out) and is byte-identical to base apart from esp_app_desc's
# time/date (image_identity.py). Identical pairs need no board run (integrator, 2026-12-01);
# a pair that differs goes to paired board runs.
#
#   tools/archive-out/pair.sh "libcoexist.a[;libcore.a...]" OUT_DIR [IMAGES]
#
# IMAGES (default "wifi ble ble-flash coex-station"):
#   wifi          check-wifi-workloads.sh's removed image (build and audit only)
#   ble, ble-flash  check-ble-workload.sh removed / removed-flash
#   coex-station  bench/app-ab/apps/coex-station, build.sh's "ours" (Wi-Fi + BLE coexistence)
#   espnow-pair   bench/app-ab/apps/espnow-pair, build.sh's "ours" (ESP-NOW against a peer board)
#   wifi-peer     check-wifi-workloads.sh's removed image with the peer-board workloads compiled in:
#                 C3_EXTRA/CANDIDATE/CANDIDATE3_WORKLOADS, C3_PEER_MESH and placeholder peer MACs
#                 (build only; the MACs are compiled in, never flashed here)
#   ble-mesh, ble-mesh-lc, ble-mesh-prov  check-ble-workload.sh mesh-removed / mesh-lc-removed /
#                 mesh-prov-removed (BLE mesh onoff_server, log-compressed, provisioner)
#   cert          check-ble-workload.sh removed with C3_BLE_ADV_ONLY=ON C3_CERT_LOCAL=ON: the cert-test
#                 start-up workload (CONFIG_ESP_PHY_ENABLE_CERT_TEST=y, evidence/c3-cert-01), the
#                 image that links librftest.a and libbttestmode.a
# Run through testq, from the repository root, with ESP-IDF sourced. Writes OUT_DIR/summary.txt,
# OUT_DIR/<image>-{identity,archive-out}.json and OUT_DIR/image-hashes.txt. Exit 1 on any failure.
set -uo pipefail
if [[ $# -lt 2 ]]; then
    echo "Usage: $0 ARCHIVES OUT_DIR [IMAGES]" >&2
    exit 2
fi
archives=$1
out=$(realpath -m "$2")
images=${3:-wifi ble ble-flash coex-station}
IFS=';' read -r -a archive_list <<< "$archives"
mkdir -p "$out"
failed=()

build() {  # build IMAGE VARIANT(base|out) -> prints the build directory
    local image=$1 variant=$2 ao= ai=$archives
    if [[ $variant == out ]]; then ao=$archives; ai=; fi
    export C3_ARCHIVE_OUT=$ao C3_ARCHIVE_IN=$ai
    case $image in
        wifi)
            C3_CHECK_OUT="$PWD/local/archive-out-pair/wifi-$variant" \
                tools/check-wifi-workloads.sh > "$out/wifi-$variant.log" 2>&1 || return 1
            echo "$PWD/local/archive-out-pair/wifi-$variant/removed" ;;
        wifi-peer)
            C3_EXTRA_WORKLOADS=ON C3_CANDIDATE_WORKLOADS=ON C3_CANDIDATE3_WORKLOADS=ON C3_PEER_MESH=ON \
            C3_PEER_STA_MAC=02:43:33:00:00:01 C3_PEER_AP_MAC=02:43:33:00:00:02 \
            C3_CHECK_OUT="$PWD/local/archive-out-pair/wifi-peer-$variant" \
                tools/check-wifi-workloads.sh > "$out/wifi-peer-$variant.log" 2>&1 || return 1
            echo "$PWD/local/archive-out-pair/wifi-peer-$variant/removed" ;;
        espnow-pair)
            C3_APP_ROLES=ours bench/app-ab/build.sh bench/app-ab/apps/espnow-pair \
                "$PWD/local/archive-out-pair/espnow-pair-$variant" > "$out/espnow-pair-$variant.log" 2>&1 || return 1
            echo "$PWD/local/archive-out-pair/espnow-pair-$variant/ours" ;;
        ble|ble-flash|ble-mesh|ble-mesh-lc|ble-mesh-prov|cert)
            local v=removed
            case $image in
                ble-flash) v=removed-flash ;;
                ble-mesh) v=mesh-removed ;;
                ble-mesh-lc) v=mesh-lc-removed ;;
                ble-mesh-prov) v=mesh-prov-removed ;;
            esac
            if [[ $image == cert ]]; then
                C3_BLE_ADV_ONLY=ON C3_CERT_LOCAL=ON tools/check-ble-workload.sh "$v" > "$out/$image-$variant.log" 2>&1 || return 1
            else
                tools/check-ble-workload.sh "$v" > "$out/$image-$variant.log" 2>&1 || return 1
            fi
            # check-ble-workload.sh has one output directory: keep this variant's build aside.
            rm -rf "$PWD/local/archive-out-pair/$image-$variant"
            mkdir -p "$PWD/local/archive-out-pair/$image-$variant"
            cp "$PWD/local/ble-check/$v/"c3_diagnostic.{elf,bin,map} "$PWD/local/archive-out-pair/$image-$variant/"
            echo "$PWD/local/archive-out-pair/$image-$variant" ;;
        coex-station)
            C3_APP_ROLES=ours bench/app-ab/build.sh bench/app-ab/apps/coex-station \
                "$PWD/local/archive-out-pair/coex-station-$variant" > "$out/coex-station-$variant.log" 2>&1 || return 1
            echo "$PWD/local/archive-out-pair/coex-station-$variant/ours" ;;
        *) echo "unknown image $image" >&2; return 2 ;;
    esac
}

: > "$out/image-hashes.txt"
for image in $images; do
    base=$(build "$image" base) || { failed+=("$image base build"); echo "FAIL $image base build" >> "$out/summary.txt"; continue; }
    outdir=$(build "$image" out) || { failed+=("$image out build"); echo "FAIL $image out build" >> "$out/summary.txt"; continue; }
    for variant in base out; do
        dir=$base
        [[ $variant == out ]] && dir=$outdir
        sha256sum "$dir/c3_diagnostic.elf" "$dir/c3_diagnostic.bin" | sed "s#$dir/##; s#\$# $image-$variant#" >> "$out/image-hashes.txt"
    done
    python3 -B bench/app-ab/blob_bytes.py "$outdir" --require-out "${archive_list[@]}" \
        --json "$out/$image-archive-out.json" > "$out/$image-archive-out.txt" || failed+=("$image require-out")
    # Named exemptions for the archives under test (identity-exemptions.json, ruling #839); the
    # flashed .bin is always cross-checked too.
    mapfile -t allow < <(python3 -B -c 'import json, sys
table = json.load(open("tools/archive-out/identity-exemptions.json"))
for archive in sys.argv[1].split(";"):
    for name in table.get(archive, {}):
        print("--allow-symbol-meta"); print(name)' "$archives")
    python3 -B tools/archive-out/image_identity.py "$base/c3_diagnostic.elf" "$outdir/c3_diagnostic.elf" \
        --bin "$base/c3_diagnostic.bin" "$outdir/c3_diagnostic.bin" "${allow[@]}" \
        --json "$out/$image-identity.json" > "$out/$image-identity.txt" || failed+=("$image identity")
    {
        echo "== $image"
        grep -h 'archive-out ' "$out/$image-archive-out.txt"
        cat "$out/$image-identity.txt"
    } >> "$out/summary.txt"
done
cat "$out/summary.txt"
if [[ ${#failed[@]} != 0 ]]; then
    printf 'FAILED: %s\n' "${failed[@]}" | tee -a "$out/summary.txt"
    exit 1
fi
echo "PASS: ${archives} out of: ${images}" | tee -a "$out/summary.txt"
