#!/usr/bin/env bash
# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
# Build and audit the coex-station images of C3 snowball 03 (libcoexist.a reach, evidence/c3-snowball-03).
#
#   tools/check-coex-workload.sh OUT_DIR [SETS]
#
# SETS (default "a c d e"), each a paired set of bench/app-ab/apps/coex-station images built by
# bench/app-ab/build.sh with the same sdkconfig layers for retail and ours:
#   a  Wi-Fi station + BLE advertising, CONFIG_APP_COEX_API and CONFIG_APP_COEX_TEARDOWN
#   c  a + sdkconfig.coex-pm (CONFIG_ESP_COEX_POWER_MANAGEMENT)
#   e  a + sdkconfig.ext-coex (BT off, external coexistence 3-wire leader on GPIO 4/5/6)
#   d  a, ours only, with C3_ROM_OVERRIDE=ON C3_ROM_OVERRIDE_ONLY=coex_hw_timer_set;coex_hw_timer_disable
#      (only those ROM-bound bodies run as C: the full override with C3_ROM_OVERRIDE_BT leaves this app
#      too little heap); also a C3_COVERAGE build over libcoexist.a (rom-override/app_coverage.c prints
#      COVER lines)
# For a, c and e a third image is ours with tools/wrap_trace.py trampolines (--first-caller, control
# phy_11p_set) over that set's stems, generated from the plain ours ELF.
#
# Environment: C3_APP_SDKCONFIG (required) is the rig layer applied to every image: SSID, throwaway
# PSK, CONFIG_ESP_PHY_MAX_WIFI_TX_POWER=10, CONFIG_BT_CTRL_DFT_TX_POWER_LEVEL_N0=y, CONFIG_APP_BLE_ADV=y,
# CONFIG_APP_COEX_API=y, CONFIG_APP_COEX_SCAN=y, CONFIG_APP_COEX_TEARDOWN=y. Run with ESP-IDF sourced, from the repository root.
#
# Every ours image gets the audits check-ble-workload.sh runs on its reconstructed variants:
# link_owners, blob_bytes --require-no-code and --require-out (the archive-out list), placement_audit,
# data_verify (against that set's retail ELF) and, with BT on, bt_regions; then graded_built_audit
# over all of them. Writes OUT_DIR/<image>/ and OUT_DIR/image-hashes.txt. Exit 1 on any failure.
set -uo pipefail
if [[ $# -lt 1 || -z ${C3_APP_SDKCONFIG:-} ]]; then
    echo "Usage: C3_APP_SDKCONFIG=rig.sdkconfig $0 OUT_DIR [SETS]" >&2
    exit 2
fi
out=$(realpath -m "$1")
sets=${2:-a c d e}
app=bench/app-ab/apps/coex-station
mkdir -p "$out"
failed=()

stems_a="coex_schm_change_phase coex_schm_timeout_process coex_schm_curr_phase_get coex_schm_interval_get
coex_schm_get_phase_by_idx coex_schm_process_restart coex_update_lpclk_interval coex_dbg_output coex_deinit
coex_core_deinit coex_version_get coex_preference_set esp_coex_status_bit_set esp_coex_status_bit_clear"
stems_c="coex_schm_flexible_period_get coex_schm_flexible_period_set coex_schm_get_phase_by_idx"
stems_e="esp_coex_external_set esp_coex_external_stop esp_coex_external_set_wire_type ic_set_extern_coex
ic_stop_extern_coex hal_clr_extern_pti hal_coex_set_wait_time hal_disable_extern_coex hal_enable_extern_coex
hal_set_extern_coex_gpio hal_set_extern_pti"
# COEX_ROMOV_ONLY (optional) replaces set d's override list; the default is unchanged.
romov_only=${COEX_ROMOV_ONLY:-"coex_hw_timer_set;coex_hw_timer_disable"}

layer() {  # layer SET -> path of the sdkconfig file for that set
    local file=$out/sdkconfig-$1
    cat "$C3_APP_SDKCONFIG" > "$file"
    case $1 in
        c) cat "$app/sdkconfig.coex-pm" >> "$file" ;;
        e) cat "$app/sdkconfig.ext-coex" >> "$file" ;;
    esac
    chmod 600 "$file"
    echo "$file"
}

build() {  # build DIR ROLES [DEFINES] with C3_APP_SDKCONFIG set
    C3_APP_ROLES=$2 C3_APP_DEFINES=${3:-} bench/app-ab/build.sh "$app" "$1" > "$1.log" 2>&1 ||
        { failed+=("build $1"); tail -20 "$1.log" >&2; return 1; }
}

audit() {  # audit OURS_DIR RETAIL_DIR
    local dir=$1 retail=$2
    python3 -B tools/link_owners.py "$dir" --json "$dir/link-owners.json" > "$dir/audit.log" || failed+=("$dir link_owners")
    python3 -B bench/app-ab/blob_bytes.py "$dir" --json "$dir/blob-bytes.json" --require-no-code >> "$dir/audit.log" ||
        failed+=("$dir blob_bytes")
    mapfile -t out_list < <(python3 -B tools/archive-out/archives.py out-list | tr ';' '\n')
    python3 -B bench/app-ab/blob_bytes.py "$dir" --require-out "${out_list[@]}" --json "$dir/archive-out.json" \
        >> "$dir/audit.log" || failed+=("$dir archive-out")
    python3 -B tools/placement_audit.py "$dir" --json "$dir/placement.json" >> "$dir/audit.log" || failed+=("$dir placement")
    python3 -B tools/data_verify.py "$dir" --quiet --json "$dir/data-verify.json" --retail "$retail" >> "$dir/audit.log" ||
        failed+=("$dir data_verify")
    if grep -q '^CONFIG_BT_ENABLED=y$' "$dir/sdkconfig"; then
        python3 -B tools/bt_regions.py "$dir" --retail "$retail" --json "$dir/bt-regions.json" >> "$dir/audit.log" ||
            failed+=("$dir bt_regions")
    fi
    audited+=("$dir")
}

audited=()
for set in $sets; do
    case $set in
        a|c|e)
            sdk=$(layer "$set")
            C3_APP_SDKCONFIG=$sdk build "$out/$set" "retail ours" || continue
            stems=stems_$set
            tr ' ' '\n' <<< "${!stems}" | sed '/^$/d' > "$out/$set-stems.txt"
            python3 -B tools/wrap_trace.py --elf "$out/$set/ours/c3_diagnostic.elf" --archive libcoexist.a \
                --stems "$out/$set-stems.txt" --control phy_11p_set --first-caller --out "$out/$set-wrap" ||
                { failed+=("wrap $set"); continue; }
            C3_APP_SDKCONFIG=$sdk build "$out/$set-traced" ours "C3_WRAP_TRACE_DIR=$out/$set-wrap" || continue
            audit "$out/$set/ours" "$out/$set/retail"
            audit "$out/$set-traced/ours" "$out/$set/retail"
            ;;
        d)
            sdk=$(layer a)
            [[ -f $out/a/retail/c3_diagnostic.elf ]] || C3_APP_SDKCONFIG=$sdk build "$out/a" retail || continue
            C3_APP_SDKCONFIG=$sdk build "$out/d" ours "C3_ROM_OVERRIDE=ON C3_ROM_OVERRIDE_ONLY=$romov_only" || continue
            C3_APP_SDKCONFIG=$sdk build "$out/d-cov" ours \
                "C3_ROM_OVERRIDE=ON C3_ROM_OVERRIDE_ONLY=$romov_only C3_COVERAGE=ON C3_COVERAGE_ARCHIVES=libcoexist.a" || continue
            audit "$out/d/ours" "$out/a/retail"
            audit "$out/d-cov/ours" "$out/a/retail"
            ;;
        *) echo "unknown set $set" >&2; exit 2 ;;
    esac
done
if [[ ${#audited[@]} != 0 ]]; then
    python3 -B tools/graded_built_audit.py "${audited[@]}" --json "$out/graded-built.json" > "$out/graded-built.txt" 2>&1 ||
        failed+=("graded_built")
fi
: > "$out/image-hashes.txt"
for bin in "$out"/*/*/c3_diagnostic.bin; do
    sha256sum "$bin" "${bin%.bin}.elf" | sed "s#$out/##" >> "$out/image-hashes.txt"
done
if [[ ${#failed[@]} != 0 ]]; then
    printf 'FAIL %s\n' "${failed[@]}" >&2
    exit 1
fi
echo "coex workload images: all audits passed ($out)"
