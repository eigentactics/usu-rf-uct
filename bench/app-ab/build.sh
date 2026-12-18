#!/usr/bin/env bash
# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
# Build an arbitrary ESP-IDF app twice: "retail" (the pinned Espressif Wi-Fi blobs) and
# "ours" (the reconstructed C, with the retail bodies removed from the archives), then
# prove which code "ours" links.
#
#   bench/app-ab/build.sh APP_DIR OUT_DIR
#
# APP_DIR is a normal ESP-IDF project (main/, optional components/ and sdkconfig.defaults).
# The app's top-level CMakeLists.txt is not used: both images build in one generated wrapper
# project, targets/esp32c3/baseline/CMakeLists.txt with the app's main/ in place of the diagnostic's, so they
# differ only in the Wi-Fi variant flags check-wifi-workloads.sh passes. The ELF is named
# c3_diagnostic.elf in both, so the project's link audits run on it unchanged.
#
# Environment:
#   C3_APP_SDKCONFIG  extra sdkconfig lines file, applied identically to both images
#                     (rig SSID/PSK, CONFIG_ESP_PHY_MAX_WIFI_TX_POWER=10, ...)
#   C3_APP_ROLES      default "retail ours"
#   C3_APP_DEFINES    extra -D settings for the ours image only (diagnostic variants, e.g.
#                     "C3_WIFI_IRAM_PLACEMENT=OFF")
#   C3_APP_RETAIL_DEFINES  extra -D settings for the retail image only (diagnostic controls, e.g.
#                     "C3_ROM_OVERRIDE=ON": the retail archives' copies of the ROM-bound bodies)
# The ours image leaves out every archive marked 'out' (tools/archive-out/archives.py; env
# C3_ARCHIVE_OUT adds archives, C3_ARCHIVE_IN brings one back for debugging, with a warning).
# Outputs OUT_DIR/{retail,ours}/c3_diagnostic.bin, OUT_DIR/ours/link-owners.json,
# OUT_DIR/*/blob-bytes.json and appends timings to OUT_DIR/build-times.jsonl.
set -euo pipefail
if [[ $# != 2 ]]; then
    echo "Usage: $0 APP_DIR OUT_DIR" >&2
    exit 2
fi
app=$(realpath "$1")
out=$(realpath -m "$2")
repo=$(cd "$(dirname "$0")/../.." && pwd)
[[ -f $app/main/CMakeLists.txt ]] || { echo "$app has no main/CMakeLists.txt" >&2; exit 2; }
proj=$out/project
mkdir -p "$proj"

# Write a file only when its content changes, so incremental builds stay incremental.
update() {
    if ! cmp -s "$1.new" "$1"; then mv "$1.new" "$1"; else rm "$1.new"; fi
}
sed -e "s|\${CMAKE_CURRENT_LIST_DIR}/\.\./\.\./\.\./|$repo/|g" -e "s|\${CMAKE_CURRENT_LIST_DIR}/\.\./\.\./\.\.\"|$repo\"|g" "$repo/targets/esp32c3/baseline/CMakeLists.txt" > "$proj/CMakeLists.txt.new"
printf '\ninclude("%s/bench/app-ab/ours.cmake")\n' "$repo" >> "$proj/CMakeLists.txt.new"
update "$proj/CMakeLists.txt"
ln -sfn "$app/main" "$proj/main"
if [[ -d $app/components ]]; then ln -sfn "$app/components" "$proj/components"; else rm -f "$proj/components"; fi
# An app with its own partition table (apps/ota-client: two OTA slots) brings it; the others
# use the project's, which the rig boards carry.
if [[ -f $app/partitions.csv ]]; then
    cp "$app/partitions.csv" "$proj/partitions.csv.new"
else
    cp "$repo/targets/esp32c3/baseline/partitions.csv" "$proj/partitions.csv.new"
fi
update "$proj/partitions.csv"
{
    cat "$repo/bench/app-ab/sdkconfig.base"
    [[ -f $app/sdkconfig.defaults ]] && cat "$app/sdkconfig.defaults"
    [[ -n ${C3_APP_SDKCONFIG:-} ]] && cat "$C3_APP_SDKCONFIG"
    true
} > "$proj/sdkconfig.defaults.new"
update "$proj/sdkconfig.defaults"

registry=$(python3 -B "$repo/tools/leaf-campaign/integration_targets.py")
mapfile -t symbols <<< "$registry"
selection=$(IFS=';'; echo "${symbols[*]}")
for role in ${C3_APP_ROLES:-retail ours}; do
    build=$out/$role
    case $role in
    retail)
        variant=(-D C3_GETTER_PILOT=OFF -D C3_BULK_SCAN_API=OFF -D C3_QUEUE_WRAPPERS=OFF -D C3_RATE_HELPERS=
                 -D C3_FREE_BSS_SOURCE= -D C3_CLEAR_BSS_SOURCE= -D C3_ARCHIVE_OUT=) ;;
    ours)
        # The same variant check-wifi-workloads.sh builds as "removed", without its probes.
        variant=(-D C3_GETTER_PILOT=removed -D C3_BULK_SCAN_API=ON -D C3_QUEUE_WRAPPERS=ON
                 -D "C3_RATE_HELPERS=$selection" -D "C3_SUPPORT_DIR=$repo/targets/esp32c3/baseline/main"
                 -D "C3_FREE_BSS_SOURCE=$repo/targets/esp32c3/baseline/main/free_bss_info.c"
                 -D "C3_CLEAR_BSS_SOURCE=$repo/targets/esp32c3/baseline/main/clear_bss_queue.c"
                 -D "C3_ARCHIVE_OUT=$(python3 -B "$repo/tools/archive-out/archives.py" out-list)") ;;
    *) echo "unknown role $role" >&2; exit 2 ;;
    esac
    if [[ $role == ours && -n ${C3_APP_DEFINES:-} ]]; then
        for define in $C3_APP_DEFINES; do variant+=(-D "$define"); done
    fi
    if [[ $role == retail && -n ${C3_APP_RETAIL_DEFINES:-} ]]; then
        for define in $C3_APP_RETAIL_DEFINES; do variant+=(-D "$define"); done
    fi
    kind=incremental
    [[ -f $build/build.ninja ]] || kind=clean
    # New defaults only reach an existing sdkconfig if it is regenerated.
    if [[ -f $build/sdkconfig && $proj/sdkconfig.defaults -nt $build/sdkconfig ]]; then
        rm "$build/sdkconfig"
    fi
    start=$(date +%s%N)
    idf.py -C "$proj" -B "$build" -D "SDKCONFIG=$build/sdkconfig" -D C3_LINK_GROUP=ON -D C3_RATE_PROBE=OFF \
        -D C3_COVERAGE=OFF "${variant[@]}" build > "$build.log" 2>&1 ||
        { grep -E -m 20 -A3 "error:|FAILED:|undefined reference" "$build.log" >&2 || tail -40 "$build.log" >&2; exit 1; }
    ms=$(( ($(date +%s%N) - start) / 1000000 ))
    seconds=$((ms / 1000)).$(printf %03d $((ms % 1000)))
    printf '{"role": "%s", "kind": "%s", "seconds": %.1f, "host": "%s", "cores": %s, "app": "%s", "bin_bytes": %s, "at": "%s"}\n' \
        "$role" "$kind" "$seconds" "$(hostname)" "$(nproc)" "$(basename "$app")" \
        "$(stat -c %s "$build/c3_diagnostic.bin")" "$(date -Is)" >> "$out/build-times.jsonl"
    echo "$role: $kind build in $seconds s"
    python3 -B "$repo/bench/app-ab/blob_bytes.py" "$build" --json "$build/blob-bytes.json" | grep -v '^  CODE'
done
if [[ " ${C3_APP_ROLES:-retail ours} " == *" ours "* ]]; then
    # Every linked ledger function must come from the C, and no retail Wi-Fi code may remain.
    python3 -B "$repo/tools/link_owners.py" "$out/ours" --json "$out/ours/link-owners.json"
    python3 -B "$repo/bench/app-ab/blob_bytes.py" "$out/ours" --require-no-wifi-code > /dev/null
    # Every linked ledger body runs from the memory retail runs it from, unless a diagnostic
    # variant (C3_APP_DEFINES) turned the placement fragment off.
    if [[ " ${C3_APP_DEFINES:-} " != *" C3_WIFI_IRAM_PLACEMENT=OFF "* ]]; then
        python3 -B "$repo/tools/gen-wifi-iram-lf.py" --check
        python3 -B "$repo/tools/placement_audit.py" "$out/ours" --json "$out/ours/placement.json"
    fi
    echo "ours: zero retail-owned ledger bodies, zero retail Wi-Fi code bytes, retail placement"
fi
