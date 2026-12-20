#!/usr/bin/env bash
# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
# Build and audit the cumulative C3 Wi-Fi diagnostic. With two arguments, run it on the board.
# With C3_BOARDQ=<rig host> (or "local") and no arguments, build for a queued rig (C3_RIG, or
# the least-loaded one), queue the paired run (C3_ROUNDS rounds, default 1) and audit every
# round in which both images passed. Exit 0 on pass/noisy, 1 on fail, 75 if inconclusive.
# C3_BOARDQ_DRY_RUN=ON (with C3_BOARDQ) builds nothing and contacts no host: it prints the
# workload and the boardq submit arguments the settings would queue, then exits 0.
set -euo pipefail
if [[ $# != 0 && $# != 2 ]]; then
    echo "Usage: $0 [BOARD_SERIAL_PATH AP_INTERFACE]" >&2
    exit 2
fi
cd "$(dirname "$0")/.."
# C3_CHECK_OUT (under local/) lets two profiles build and audit side by side.
out=${C3_CHECK_OUT:-$PWD/local/cumulative-check}
mkdir -p "$out"
boardq=()
if [[ $# == 0 && -n ${C3_BOARDQ:-} ]]; then
    boardq=(python3 -B tools/boardq.py)
    if [[ $C3_BOARDQ != local ]]; then boardq+=(--host "$C3_BOARDQ"); fi
    if [[ ${C3_BOARDQ_DRY_RUN:-OFF} == ON ]]; then
        C3_RIG=${C3_RIG:-dry-run-rig}
    else
        C3_RIG=${C3_RIG:-$("${boardq[@]}" pick)}
        # The rig's AP identity is compiled into both images.
        eval "$("${boardq[@]}" rig-env "$C3_RIG")"
        # C3_TX_POWER_DBM (opt-in) builds both images quieter than the rig allows, never louder.
        if [[ -n ${C3_TX_POWER_DBM:-} ]]; then
            if [[ -n $C3_MAX_TX_POWER_DBM && $C3_TX_POWER_DBM -gt $C3_MAX_TX_POWER_DBM ]]; then
                echo "C3_TX_POWER_DBM=$C3_TX_POWER_DBM is above $C3_RIG's cap of $C3_MAX_TX_POWER_DBM dBm" >&2
                exit 2
            fi
            C3_MAX_TX_POWER_DBM=$C3_TX_POWER_DBM
        fi
        echo "Building for queued rig $C3_RIG (channel $C3_SCAN_CHANNEL${C3_MAX_TX_POWER_DBM:+, max $C3_MAX_TX_POWER_DBM dBm})"
    fi
fi
# A second rig in radio range must override all four so the two APs never collide.
channel=${C3_SCAN_CHANNEL:-6}
ap_ssid=${C3_AP_SSID:-C3-Prime-Rate-Test}
export C3_AP_BSSID=${C3_AP_BSSID:-02:43:33:50:52:01}
probe_ssid=${C3_PROBE_SSID:-C3-Prime-Rate-Probe}
# Optional workloads (all off by default): WPA2 host AP, board SoftAP with a host
# client, and per-function coverage of the reconstructed sources.
export C3_AP_PSK=${C3_AP_PSK:-} C3_PROBE_PSK=${C3_PROBE_PSK:-}
security=open
[[ -n $C3_AP_PSK ]] && security=wpa2-ccmp
# Opt-in hostapd AP security profile (tools/security_ap.py, fixtures/candidates-02), compiled
# into both images: wpa3-transition-pmf and wpa3-sae need C3_AP_PSK, owe takes none.
ap_security=${C3_AP_SECURITY:-}
case $ap_security in
    "") ;;
    wpa3-transition-pmf|wpa3-sae|wpa2-hostapd)
        [[ -n $C3_AP_PSK ]] || { echo "C3_AP_SECURITY=$ap_security needs C3_AP_PSK" >&2; exit 2; }
        security=$ap_security ;;
    owe) security=owe ;;
    *) echo "C3_AP_SECURITY must be wpa3-transition-pmf, wpa3-sae, owe or wpa2-hostapd" >&2; exit 2 ;;
esac
softap_client=${C3_SOFTAP_CLIENT:-OFF}
coverage=${C3_COVERAGE:-OFF}
coverage_archives=${C3_COVERAGE_ARCHIVES:-libnet80211.a}
extra=${C3_EXTRA_WORKLOADS:-OFF}
# Candidate-reach API steps (evidence/candidates-01); needs C3_EXTRA_WORKLOADS=ON.
candidates=${C3_CANDIDATE_WORKLOADS:-OFF}
# Second candidate batch (fixtures/candidates-02: A-MPDU traffic, action-frame RX, host-driven
# PMF steps); needs C3_CANDIDATE_WORKLOADS=ON.
candidates2=${C3_CANDIDATE2_WORKLOADS:-OFF}
# Third batch (fixtures/candidates-03): with C3_PEER_STA_MAC / C3_PEER_AP_MAC, ESP-NOW and FTM
# steps against a peer board running fixtures/candidates-03/peer; under C3_AP_SECURITY=
# wpa2-hostapd, CSA, WPS and PEAP steps. Needs C3_CANDIDATE_WORKLOADS=ON. C3_FTM=ON turns on
# CONFIG_ESP_WIFI_FTM_ENABLE (initiator and responder) in both images.
candidates3=${C3_CANDIDATE3_WORKLOADS:-OFF}
# C3 reach workloads (evidence/c3-reach-02): long power save with host traffic, TX power steps,
# fixed rates, receive-only channel changes and a Wi-Fi restart. Needs C3_CANDIDATE_WORKLOADS=ON.
reach=${C3_REACH_WORKLOADS:-OFF}
# C3_PS_BCAST_PROBE=ON (with C3_REACH_WORKLOADS=ON): the reach phase runs only the modem-sleep
# broadcast probe (tools/leaf-campaign/reach_workloads.c).
ps_bcast=${C3_PS_BCAST_PROBE:-OFF}
# C3_REACH_HOME_CHANNELS=ON (with C3_REACH_WORKLOADS=ON): the channel phase stays on channel 6 and
# C3_SCAN_CHANNEL (bench radio rule).
home_channels=${C3_REACH_HOME_CHANNELS:-OFF}
# C3_TARGETED_WORKLOADS=ON (with C3_REACH_WORKLOADS=ON): the image-1 targeted phase; both images get
# CONFIG_ESP_WIFI_CSI_ENABLED (set before the first build of a fresh build directory).
targeted=${C3_TARGETED_WORKLOADS:-OFF}
# C3_ESPNOW_SWEEP=ON (with C3_REACH_WORKLOADS=ON): the reach phase runs only the ESP-NOW API sweep.
espnow_sweep=${C3_ESPNOW_SWEEP:-OFF}
# C3_LIGHT_SLEEP=ON (with C3_REACH_WORKLOADS=ON): the reach phase runs only the light-sleep phase; both
# images get CONFIG_PM_ENABLE and tickless idle (set before the first build of a fresh build directory).
# C3_PHY_CAL=ON (opt-in, evidence/c3-snowball-08/libphy): CONFIG_ESP_PHY_CALIBRATION_AND_DATA_STORAGE=y with
# CONFIG_ESP_PHY_CALIBRATION_MODE=0 (ESP-IDF's defaults; sdkconfig.defaults turns storage off), and the
# diagnostic initialises NVS first. C3_PHY_CAL_ERASE=ON: erase the stored calibration once, on the first
# boot, through esp_phy_erase_cal_data_in_nvs(). C3_PHY_INIT_PARTITION=ON: CONFIG_ESP_PHY_INIT_DATA_IN_PARTITION=y
# (ESP-IDF builds phy_init_data.bin into flash_args at the phy_init partition). All before the first build
# of a fresh C3_CHECK_OUT, like C3_FTM.
phy_cal=${C3_PHY_CAL:-OFF}
phy_cal_erase=${C3_PHY_CAL_ERASE:-OFF}
phy_init_partition=${C3_PHY_INIT_PARTITION:-OFF}
for value in "$phy_cal" "$phy_cal_erase" "$phy_init_partition"; do
    [[ $value == ON || $value == OFF ]] || { echo "C3_PHY_CAL, C3_PHY_CAL_ERASE and C3_PHY_INIT_PARTITION must be ON or OFF" >&2; exit 2; }
done
[[ $phy_cal_erase == OFF || $phy_cal == ON ]] || { echo "C3_PHY_CAL_ERASE needs C3_PHY_CAL=ON" >&2; exit 2; }
light_sleep=${C3_LIGHT_SLEEP:-OFF}
# C3_PS_WORKLOADS=ON (with C3_LIGHT_SLEEP=ON): the group A power-save phase; both images also get
# CONFIG_ESP_PHY_MAC_BB_PD, CONFIG_ESP_WIFI_SLP_BEACON_LOST_OPT and CONFIG_ESP_WIFI_BSS_MAX_IDLE_SUPPORT
# (set before the first build of a fresh build directory). Run with the wpa2-plain hostapd AP (beacon-pause).
ps_workloads=${C3_PS_WORKLOADS:-OFF}
# C3_TXOP_WORKLOADS=ON (with C3_REACH_WORKLOADS=ON, default chain): the group D phase.
txop_workloads=${C3_TXOP_WORKLOADS:-OFF}
# C3_DOWNLINK_WORKLOADS=ON (with C3_REACH_WORKLOADS=ON, default chain): the downlink phase and the
# heap-exhausted final teardown. Run with the default NetworkManager AP (host traffic, agg, delba).
downlink_workloads=${C3_DOWNLINK_WORKLOADS:-OFF}
# C3_TXOP_SATURATE=ON (with C3_DOWNLINK_WORKLOADS=ON): an unpaced AC_VI burst in the legacy step.
txop_saturate=${C3_TXOP_SATURATE:-OFF}
# C3_SECURITY_WORKLOADS=ON (default chain): the group C phase; run against a wpa2-tkip AP
# (capture-passive-pair --security wpa2-tkip). C3_SOFTAP_PMF=ON (with C3_SOFTAP_CLIENT=ON): the board
# SoftAP requires PMF; the host joins with --softap-pmf.
security_workloads=${C3_SECURITY_WORKLOADS:-OFF}
softap_pmf=${C3_SOFTAP_PMF:-OFF}
# C3_SOFTAP_STAY=ON (with C3_SOFTAP_CLIENT=ON): the SoftAP keeps the scan channel; the host leaves and rejoins once.
softap_stay=${C3_SOFTAP_STAY:-OFF}
[[ $ps_workloads == OFF || $light_sleep == ON ]] || { echo "C3_PS_WORKLOADS needs C3_LIGHT_SLEEP=ON" >&2; exit 2; }
# C3_UART_CONSOLE=ON (opt-in): UART0 is the primary console and USB-Serial-JTAG the secondary, in both
# images, so a USB-UART adapter on GPIO21/20 sees the console through light sleep. With
# C3_CONSOLE_PORT=<adapter's serial path> direct board runs read the console from that port.
uart_console=${C3_UART_CONSOLE:-OFF}
# C3_WRAP_TRACE_DIR (opt-in): tools/wrap_trace.py output, linked into the source image only.
wrap_trace=${C3_WRAP_TRACE_DIR:-}
peer_sta=${C3_PEER_STA_MAC:-} peer_ap=${C3_PEER_AP_MAC:-}
# C3_PEER_MESH=ON: an ESP-WIFI-MESH root phase with the peer board as a mesh node (peer built
# with -D C3_PEER_MESH=ON).
peer_mesh=${C3_PEER_MESH:-OFF}
# C3_MESH_CHILDREN (with C3_PEER_MESH=ON): peer nodes the root accepts as children (default 1).
mesh_children=${C3_MESH_CHILDREN:-1}
[[ $mesh_children =~ ^[1-4]$ ]] || { echo "C3_MESH_CHILDREN must be 1-4" >&2; exit 2; }
# C3_MESH_SCENARIOS=ON (opt-in; evidence/c3-snowball-08): both images run only the two-node mesh
# scenario C3_MESH_SCENARIO (a-g) once, with the mesh peer (fixed root in b, f, g); no rig AP, scan or beacon
# capture. Needs C3_MESH_SCEN_ID, C3_MESH_SCEN_PSK, C3_MESH_SCEN_ROUTER and C3_MESH_SCEN_TX_DBM in the
# environment (random per round, never committed) and C3_SCAN_CHANNEL 1 or 6.
mesh_scenarios=${C3_MESH_SCENARIOS:-OFF}
mesh_scenario=${C3_MESH_SCENARIO:-a}
# C3_STATE_DUMP_DIR (opt-in, c3-snowball-08 option ii): tools/mesh_state_dump/gen.py output, linked into
# the RETAIL image only, so the dumped entry state is retail's own.
state_dump=${C3_STATE_DUMP_DIR:-}
ftm=${C3_FTM:-OFF}
api_smoke=${C3_API_LINK_SMOKE:-OFF}
# Optional semicolon-separated subset of the cumulative selection to build from the Rust pilot.
rust_helpers=${C3_RUST_HELPERS:-}
# Opt-in ROM override of the source image only (evidence/rom-override-01): link the C
# for the ledger bodies esp32c3.rom.ld binds to mask ROM. Retail is unchanged.
rom_override=${C3_ROM_OVERRIDE:-OFF}
# Archive-out of the source image (tools/archive-out/archive_out.cmake, fixtures/archive-out-*):
# every archive marked 'out' in tools/archive-out/archives.json, plus any in C3_ARCHIVE_OUT,
# minus C3_ARCHIVE_IN (debugging only; loud warning), is left out of the link entirely and checked
# with blob_bytes.py --require-out. Retail is unchanged.
archive_out=$(python3 -B tools/archive-out/archives.py out-list)
# SCANPROF scan profiles (verify-scan-profiles.py) run in every board image. The OWE-transition
# SSIDs come from the rig (boardq rig "owe"); without them the OWE comparisons are skipped.
scan_profiles=${C3_SCAN_PROFILES:-ON}
export C3_OWE_OPEN_SSID=${C3_OWE_OPEN_SSID:-} C3_OWE_SSID=${C3_OWE_SSID:-} C3_OWE_BSSID=${C3_OWE_BSSID:-}
# Optional max Wi-Fi TX power in dBm (10-20) for both images, from the rig's "max_tx_power_dbm".
# Empty keeps the IDF default of 20 dBm.
tx_power=${C3_MAX_TX_POWER_DBM:-}
if [[ -n $tx_power && ! $tx_power =~ ^(1[0-9]|20)$ ]]; then
    echo "C3_MAX_TX_POWER_DBM must be an integer from 10 to 20" >&2
    exit 2
fi
# The boardq workload label and submit flags. Plain if blocks: a `$([[ ... ]] && echo ...)`
# that ends on a false test makes an assignment fail under set -e (the script used to exit here,
# silently, unless both C3_EXTRA_WORKLOADS and C3_API_LINK_SMOKE were ON).
boardq_submit_args() {
    local workload=$security
    if [[ $softap_client == ON ]]; then workload+=+softap; fi
    if [[ $extra == ON ]]; then workload+=+extra; fi
    if [[ $candidates == ON ]]; then workload+=+cand; fi
    if [[ $candidates2 == ON ]]; then workload+=+cand2; fi
    if [[ $candidates3 == ON ]]; then workload+=+cand3; fi
    if [[ $reach == ON ]]; then workload+=+reach; fi
    if [[ $ps_bcast == ON ]]; then workload+=+psbcast; fi
    if [[ $home_channels == ON ]]; then workload+=+homech; fi
    if [[ $targeted == ON ]]; then workload+=+targeted; fi
    if [[ $espnow_sweep == ON ]]; then workload+=+nowsweep; fi
    if [[ $light_sleep == ON ]]; then workload+=+lightsleep; fi
    if [[ $ps_workloads == ON ]]; then workload+=+ps; fi
    if [[ $txop_workloads == ON ]]; then workload+=+txop; fi
    if [[ $downlink_workloads == ON ]]; then workload+=+downlink; fi
    if [[ $txop_saturate == ON ]]; then workload+=+saturate; fi
    if [[ $security_workloads == ON ]]; then workload+=+security; fi
    if [[ $softap_pmf == ON ]]; then workload+=+softappmf; fi
    if [[ $softap_stay == ON ]]; then workload+=+softapstay; fi
    if [[ -n $peer_sta || -n $peer_ap ]]; then workload+=+peer; fi
    if [[ $peer_mesh == ON ]]; then workload+=+mesh; fi
    if [[ $mesh_scenarios == ON ]]; then workload+=+meshscen-$mesh_scenario; fi
    if [[ $ftm == ON ]]; then workload+=+ftm; fi
    if [[ $coverage == ON ]]; then workload+=+coverage; fi
    if [[ $api_smoke == ON ]]; then workload+=+api; fi
    if [[ $rom_override == ON ]]; then workload+=+romov; fi
    if [[ -n $rust_helpers ]]; then workload+=+rust; fi
    # Leaving out the 'out' archives is the default and gets no label; label only a departure.
    if [[ -n ${C3_ARCHIVE_OUT:-} ]]; then workload+=+out; fi
    if [[ -n ${C3_ARCHIVE_IN:-} ]]; then workload+=+in; fi
    submit=(submit --rig "$C3_RIG" --workload "$workload" --task "Cumulative Wi-Fi regression"
            --security "$security")
    if [[ $softap_client == ON ]]; then submit+=(--softap-client); fi
    submit+=(--rounds "${C3_ROUNDS:-1}"
             --retail "$out/retail/c3_diagnostic.bin" --source "$out/removed/c3_diagnostic.bin")
}
if [[ ${#boardq[@]} != 0 && ${C3_BOARDQ_DRY_RUN:-OFF} == ON ]]; then
    boardq_submit_args
    printf 'dry run: %s' "${boardq[*]}"
    printf ' %q' "${submit[@]}"
    printf '\n'
    exit 0
fi
# Kconfig keeps an existing sdkconfig's value over the defaults, so set it in the build's
# sdkconfig: a partial sdkconfig before the first build, or the one line in an existing one.
set_tx_power() {
    local config=$1/sdkconfig want=${tx_power:-20}
    mkdir -p "$1"
    if [[ -f $config ]]; then
        grep -qx "CONFIG_ESP_PHY_MAX_WIFI_TX_POWER=$want" "$config" && return
        sed -i '/^CONFIG_ESP_PHY_MAX_WIFI_TX_POWER=/d' "$config"
        echo "CONFIG_ESP_PHY_MAX_WIFI_TX_POWER=$want" >> "$config"
    elif [[ -n $tx_power ]]; then
        echo "CONFIG_ESP_PHY_MAX_WIFI_TX_POWER=$want" > "$config"
    fi
}
# FTM (C3_FTM=ON) is set the same way, before the first build of a fresh build directory.
set_kconfig() {
    local config=$1/sdkconfig line lines=()
    [[ $ftm == ON ]] && lines+=(CONFIG_ESP_WIFI_FTM_ENABLE=y CONFIG_ESP_WIFI_FTM_INITIATOR_SUPPORT=y
                                CONFIG_ESP_WIFI_FTM_RESPONDER_SUPPORT=y)
    [[ $light_sleep == ON ]] && lines+=(CONFIG_PM_ENABLE=y CONFIG_FREERTOS_USE_TICKLESS_IDLE=y)
    [[ ${targeted:-OFF} == ON ]] && lines+=(CONFIG_ESP_WIFI_CSI_ENABLED=y)
    [[ ${ps_workloads:-OFF} == ON ]] && lines+=(CONFIG_ESP_PHY_MAC_BB_PD=y CONFIG_ESP_WIFI_SLP_BEACON_LOST_OPT=y
                                              CONFIG_ESP_WIFI_BSS_MAX_IDLE_SUPPORT=y)
    [[ ${phy_cal:-OFF} == ON ]] && lines+=(CONFIG_ESP_PHY_CALIBRATION_AND_DATA_STORAGE=y CONFIG_ESP_PHY_CALIBRATION_MODE=0)
    [[ ${phy_init_partition:-OFF} == ON ]] && lines+=(CONFIG_ESP_PHY_INIT_DATA_IN_PARTITION=y)
    [[ $uart_console == ON ]] && lines+=(CONFIG_ESP_CONSOLE_UART_DEFAULT=y CONFIG_ESP_CONSOLE_USB_SERIAL_JTAG=n
                                         CONFIG_ESP_CONSOLE_SECONDARY_USB_SERIAL_JTAG=y CONFIG_ESP_CONSOLE_SECONDARY_NONE=n)
    [[ ${#lines[@]} == 0 ]] && return 0
    for line in "${lines[@]}"; do
        local name=${line%%=*} text=$line
        [[ $line == *=n ]] && text="# $name is not set"
        grep -qx "$text" "$config" 2>/dev/null && continue
        sed -i "/^${name}=/d; /^# ${name} is not set/d" "$config" 2>/dev/null || true
        echo "$text" >> "$config"
    done
}
common=(-D "C3_SCAN_CHANNEL=$channel" -D "C3_AP_SSID=$ap_ssid" -D "C3_AP_BSSID=$C3_AP_BSSID"
        -D "C3_PROBE_SSID=$probe_ssid" -D "C3_AP_PSK=$C3_AP_PSK" -D "C3_PROBE_PSK=$C3_PROBE_PSK"
        -D "C3_SOFTAP_CLIENT=$softap_client" -D "C3_PHY_CAL=$phy_cal" -D "C3_PHY_CAL_ERASE=$phy_cal_erase" -D "C3_COVERAGE=$coverage" -D "C3_LINK_GROUP=${C3_LINK_GROUP:-ON}" -D "C3_COVERAGE_ARCHIVES=$coverage_archives" -D "C3_EXTRA_WORKLOADS=$extra" -D "C3_CANDIDATE_WORKLOADS=$candidates" -D "C3_CANDIDATE2_WORKLOADS=$candidates2" -D "C3_CANDIDATE3_WORKLOADS=$candidates3" -D "C3_REACH_WORKLOADS=$reach" -D "C3_PS_BCAST_PROBE=$ps_bcast" -D "C3_REACH_HOME_CHANNELS=$home_channels" -D "C3_TARGETED_WORKLOADS=$targeted" -D "C3_ESPNOW_SWEEP=$espnow_sweep" -D "C3_LIGHT_SLEEP=$light_sleep" -D "C3_PS_WORKLOADS=$ps_workloads" -D "C3_TXOP_WORKLOADS=$txop_workloads" -D "C3_DOWNLINK_WORKLOADS=$downlink_workloads" -D "C3_TXOP_SATURATE=$txop_saturate" -D "C3_SECURITY_WORKLOADS=$security_workloads" -D "C3_SOFTAP_PMF=$softap_pmf" -D "C3_SOFTAP_STAY=$softap_stay" -D "C3_PEER_STA_MAC=$peer_sta" -D "C3_PEER_AP_MAC=$peer_ap" -D "C3_PEER_MESH=$peer_mesh" -D "C3_MESH_CHILDREN=$mesh_children" -D "C3_MESH_SCENARIOS=$mesh_scenarios" -D "C3_MESH_SCENARIO=$mesh_scenario" -D "C3_AP_SECURITY=$ap_security" -D "C3_API_LINK_SMOKE=$api_smoke" -D "C3_SCAN_PROFILES=$scan_profiles" -D "C3_OWE_OPEN_SSID=$C3_OWE_OPEN_SSID" -D "C3_OWE_SSID=$C3_OWE_SSID" -D "C3_OWE_BSSID=$C3_OWE_BSSID" -D C3_FREE_BSS_PROBE=ON -D C3_CLEAR_BSS_PROBE=ON -D C3_RATE_PROBE=ON)
registry=$(python3 -B tools/leaf-campaign/integration_targets.py)
mapfile -t symbols <<< "$registry"
selection=$(IFS=';'; echo "${symbols[*]}")
audit_symbols=("${symbols[@]}")
if [[ -n $rust_helpers ]]; then
    IFS=';' read -r -a requested_rust_symbols <<< "$rust_helpers"
    for symbol in "${requested_rust_symbols[@]}"; do
        [[ " ${audit_symbols[*]} " == *" $symbol "* ]] || audit_symbols+=("$symbol")
    done
fi
for role in retail removed; do
    build_dir="$out/$role"
    variant=(-D C3_BULK_SCAN_API=OFF -D C3_QUEUE_WRAPPERS=OFF -D C3_RATE_HELPERS= -D C3_RUST_HELPERS= -D C3_FREE_BSS_SOURCE= -D C3_CLEAR_BSS_SOURCE=
             -D C3_ARCHIVE_OUT= -D C3_WRAP_TRACE_DIR= -D "C3_STATE_DUMP_DIR=$state_dump")
    if [[ $role == removed ]]; then
        variant=(-D C3_BULK_SCAN_API=ON -D C3_QUEUE_WRAPPERS=ON -D "C3_RATE_HELPERS=$selection" -D "C3_RUST_HELPERS=$rust_helpers"
                 -D "C3_FREE_BSS_SOURCE=$PWD/targets/esp32c3/baseline/main/free_bss_info.c"
                 -D "C3_CLEAR_BSS_SOURCE=$PWD/targets/esp32c3/baseline/main/clear_bss_queue.c"
                 -D "C3_ARCHIVE_OUT=$archive_out" -D "C3_WRAP_TRACE_DIR=$wrap_trace" -D C3_STATE_DUMP_DIR=
                 -D "C3_ROM_OVERRIDE=$rom_override" -D "C3_ROM_OVERRIDE_TABLES=${C3_ROM_OVERRIDE_TABLES:-rom}"
                 -D "C3_ROM_OVERRIDE_ONLY=${C3_ROM_OVERRIDE_ONLY:-}" -D "C3_ROM_OVERRIDE_EXCLUDE=${C3_ROM_OVERRIDE_EXCLUDE:-}"
                 -D "C3_ROM_OVERRIDE_IRAM=${C3_ROM_OVERRIDE_IRAM:-ON}")
    fi
    set_tx_power "$build_dir"
    set_kconfig "$build_dir"
    idf.py -C targets/esp32c3/baseline -B "$build_dir" -D "SDKCONFIG=$build_dir/sdkconfig" \
        -D "C3_GETTER_PILOT=$role" "${common[@]}" "${variant[@]}" build
    grep -qx "CONFIG_ESP_PHY_MAX_WIFI_TX_POWER=${tx_power:-20}" "$build_dir/sdkconfig" ||
        { echo "$build_dir/sdkconfig does not have max TX power ${tx_power:-20} dBm" >&2; exit 1; }
    if [[ $uart_console == ON ]]; then
        grep -qx CONFIG_ESP_CONSOLE_UART_DEFAULT=y "$build_dir/sdkconfig" &&
            grep -qx CONFIG_ESP_CONSOLE_SECONDARY_USB_SERIAL_JTAG=y "$build_dir/sdkconfig" ||
            { echo "$build_dir/sdkconfig does not make UART0 the console (use a fresh C3_CHECK_OUT)" >&2; exit 1; }
    fi
    if [[ $phy_cal == ON ]]; then
        grep -qx CONFIG_ESP_PHY_CALIBRATION_AND_DATA_STORAGE=y "$build_dir/sdkconfig" &&
            grep -qx CONFIG_ESP_PHY_CALIBRATION_MODE=0 "$build_dir/sdkconfig" ||
            { echo "$build_dir/sdkconfig does not store PHY calibration data in mode 0 (use a fresh C3_CHECK_OUT)" >&2; exit 1; }
    fi
    if [[ $phy_init_partition == ON ]]; then
        grep -qx CONFIG_ESP_PHY_INIT_DATA_IN_PARTITION=y "$build_dir/sdkconfig" ||
            { echo "$build_dir/sdkconfig does not read PHY init data from the partition (use a fresh C3_CHECK_OUT)" >&2; exit 1; }
    fi
    if [[ $light_sleep == ON ]]; then
        grep -qx CONFIG_PM_ENABLE=y "$build_dir/sdkconfig" && grep -qx CONFIG_FREERTOS_USE_TICKLESS_IDLE=y "$build_dir/sdkconfig" ||
            { echo "$build_dir/sdkconfig does not enable PM and tickless idle (use a fresh C3_CHECK_OUT)" >&2; exit 1; }
    fi
    if [[ $ps_workloads == ON ]]; then
        for line in CONFIG_ESP_PHY_MAC_BB_PD=y CONFIG_ESP_WIFI_SLP_BEACON_LOST_OPT=y CONFIG_ESP_WIFI_BSS_MAX_IDLE_SUPPORT=y; do
            grep -qx "$line" "$build_dir/sdkconfig" ||
                { echo "$build_dir/sdkconfig lacks $line (use a fresh C3_CHECK_OUT)" >&2; exit 1; }
        done
    fi
    if [[ $ftm == ON ]]; then
        grep -qx CONFIG_ESP_WIFI_FTM_INITIATOR_SUPPORT=y "$build_dir/sdkconfig" ||
            { echo "$build_dir/sdkconfig does not enable the FTM initiator" >&2; exit 1; }
    elif grep -qx CONFIG_ESP_WIFI_FTM_ENABLE=y "$build_dir/sdkconfig"; then
        echo "$build_dir/sdkconfig enables FTM without C3_FTM=ON (use a fresh C3_CHECK_OUT)" >&2; exit 1
    fi
    python3 -B tools/audit-getter-link.py "$role" "$build_dir" --free-bss --clear-bss --queue-wrappers --bulk-api
done
# Every linked ledger function must come from the C.
python3 -B tools/link_owners.py "$out/removed" --json "$out/link-owners.json"
# ... and no C definition displaces an ESP-IDF one that retail links (fixtures/ftm-fix-01: weak
# zero FTM calibration words kept esp_wifi's ftm_load_calibration.c out of the image).
python3 -B tools/shadow_audit.py "$out/retail" "$out/removed" --json "$out/shadow-audit.json"
# ... and from the source the ledger grades (the object DWARF puts each symbol in).
python3 -B tools/graded_built_audit.py "$out/removed" --json "$out/graded-built.json"
# Every C definition of a retail data object must match it (size, alignment, section kind,
# bytes, relocations by symbol name), and say which retail data members still link.
python3 -B tools/data_verify.py "$out/removed" --retail "$out/retail" --quiet --json "$out/data-verify.json"
python3 -B bench/app-ab/blob_bytes.py "$out/removed" --members --json "$out/blob-bytes.json" --require-no-wifi-code
if [[ -n $archive_out ]]; then
    IFS=';' read -r -a out_archives <<< "$archive_out"
    python3 -B bench/app-ab/blob_bytes.py "$out/removed" --require-out "${out_archives[@]}" \
        --json "$out/archive-out.json"
fi
# ... and run from the memory retail runs it from (IRAM or flash), in both images.
python3 -B tools/gen-wifi-iram-lf.py --check
for role in retail removed; do
    python3 -B tools/placement_audit.py "$out/$role" --json "$out/placement-$role.json"
done
# C callers the link audit trusts besides the registry bodies: C functions in other
# translation units, and static helpers of the complete scan bodies that now make the
# calls retail scan_parse_beacon / scan_add_ssid made (queue_scan_result -> check_bss_queue).
source_callers=()
for caller in \
    wifi_get_ap_list_process wifi_create_softap wifi_destroy_softap wifi_nvs_validate_ap_ssid \
    wifi_nvs_load hostap_input hostap_recv_mgmt recv_auth ieee80211_hostapd_ps_txcb \
    ieee80211_hostap_attach hostap_auth_open hostap_recv_ctl ap_try_sa_query_process \
    ieee80211_hostapd_beacon_txcb wifi_softap_start wifi_softap_stop ieee80211_hostap_send_beacon \
    hostap_handle_timer ap_try_sa_query ap_sa_query_timeout scan_done scan_op_end scan_next_channel \
    scan_op_start scan_enter_oper_channel_handler scan_start_handler scan_enter_oper_channel \
    scan_inter_channel_timeout scan_connect_state scan_parse_beacon scan_profile_check \
    parse_rsn_and_update_flag ieee80211_chm_dwell ieee80211_scan_enter_op_chan ieee80211_scan_inter_chan \
    ieee80211_hostap_handle ieee80211_send_beacon ieee80211_probe_send ieee80211_ap_try_sa_query \
    ieee80211_ap_sa_query_timeout ieee80211_sta_try_sa_query ieee80211_sta_sa_query_timeout \
    ieee80211_addba ieee80211_ampdu_age_handle ieee80211_csa ieee80211_beacon ieee80211_handshake \
    ieee80211_auth ieee80211_assoc ieee80211_sta_retry_assoc ieee80211_cnx_connect_next_ap \
    ieee80211_send_wake_null ieee80211_sta_reset_rmac ieee80211_timer_connect ieee80211_timer_do_process \
    ieee80211_register_hostap_timer wifi_log ftm_initiator_session_end ftm_initiator_session_abort \
    ftm_initiator_start_session ftm_initiator_on_disconnect ftm_responder_on_peer_leave sta_recv_assoc \
    sta_recv_mgmt sta_input ieee80211_sta_new_state wifi_station_start wifi_station_stop \
    sta_eapol_txdone_cb sta_bip_check sta_rx_eapol sta_rx_csa sta_auth_shared sta_auth_open sta_auth_ft \
    sta_auth_sae sta_try_sa_query_process sta_sa_query_process_timeout sta_retry_assoc \
    sta_update_power_off_reset_flag ieee80211_send_probereq ieee80211_beacon_construct \
    ieee80211_alloc_proberesp ieee80211_assoc_req_construct ieee80211_assoc_resp_construct \
    ieee80211_auth_construct ieee80211_deauth_construct ieee80211_disassoc_construct \
    ieee80211_beacon_alloc ieee80211_send_mgmt ieee80211_send_proberesp ieee80211_send_nulldata \
    ieee80211_send_deauth_no_bss ieee80211_output_process ieee80211_output_do \
    ieee80211_output_raw_process ieee80211_encap_esfbuf ieee80211_mgmt_output ieee80211_tx_mgt_cb \
    ieee80211_pm_tx_null_process ieee80211_encap_null_data ieee80211_encap_keep_alive_data \
    esp_wifi_80211_tx ieee80211_output esp_wifi_internal_tx esp_wifi_internal_tx_by_ref \
    ieee80211_output_init ieee80211_encap_amsdu ieee80211_output_pending_eb ieee80211_send_setup \
    ieee80211_set_tx_desc ieee80211_post_hmac_tx ieee80211_alloc_tx_buf ieee80211_wapi_alloc_tx_buf \
    ieee80211_add_extcap ieee80211_setup_robust_mgmtframe ieee80211_get_robustmgtframe \
    ieee80211_vnd_lora_ie_size ieee80211_vnd_lora_ie_set cnx_assoc_timeout cnx_auth_done \
    cnx_auth_timeout cnx_beacon_timeout cnx_bss_alloc cnx_choose_rc cnx_connect_next_ap \
    cnx_connect_next_ap_timeout cnx_connect_op cnx_connect_to_bss cnx_csa_fn cnx_csa_fn_process \
    cnx_do_handoff cnx_get_next_rc cnx_handshake_timeout cnx_node_join cnx_node_leave cnx_node_remove \
    cnx_obss_scan cnx_obss_scan_done_cb cnx_probe_rc cnx_softap_csa cnx_sta_connect_cmd cnx_sta_leave \
    cnx_sta_scan_cmd cnx_traverse_rc_lis_done cnx_update_bss cnx_update_bss_more esp_wifi_scan_start \
    esp_wifi_vnd_lora_enable get_total_scan_time wifi_check_chan_param ic_set_sta \
    ieee80211_max_bandwidth_negotiation_process mgd_probe_send_timeout _do_wifi_disconnect \
    _do_wifi_start _do_wifi_stop addba_timeout chip_disable chip_enable chm_change_channel \
    chm_end_op_timeout create_new_bss_for_sa_query_failed_sta esp_sta_reset_rmac_process \
    esp_wifi_scan_get_ap_num esp_wifi_send_deauth_local ftm_initiator_negotiate_session \
    ftm_request_timeout ftm_send_initial_resp ftm_resp_allocate_para ftm_initiator_process_resp \
    ftm_initiator_start_session ht_recv_action_ba_addba_request ieee80211_add_htinfo_body ieee80211_alloc_deauth \
    ieee80211_ampdu_request ieee80211_ampdu_timeout ieee80211_ht_attach ieee80211_ht_updatehtcap \
    ieee80211_ht_updateparams ieee80211_parse_rsn ieee80211_protocol_attach ieee80211_recv_sa_query_req \
    ieee80211_recv_sa_query_resp ieee80211_set_phy_bw ieee80211_sta_disconnect ieee80211_sta_scan \
    ieee80211_update_channel public_recv_action_ht2040_coex roc_op_end roc_op_start roc_sess_handler \
    scan_add_owe_channel send_wake_null_timeout sta_assoc_comeback sta_sa_query_timeout \
    sta_set_rmac_restart sta_try_sa_query wifi_ap_remove_sta_node_process \
    wifi_ap_sta_sae_auth_done_process wifi_connect_process wifi_deinit wifi_get_ap_info_process wifi_get_channel_process \
    wifi_hmac_init wifi_hw_start wifi_hw_stop wifi_init_process wifi_nvs_validate_ap_chan \
    wifi_scan_restore_random_mac wifi_scan_start_process wifi_send_mgmt_frame wifi_set_channel_process \
    wifi_set_config_process wifi_set_mode_process wifi_set_rxcb_process wifi_softap_get_config \
    wifi_softap_set_config wifi_sta_change_mac_internal wifi_sta_restore_default_mac wifi_start_process \
    wifi_station_get_config_local wifi_station_save_ap_channel wifi_station_set_config_local_2 \
    wifi_stop_old_mode wifi_stop_process wifi_stop_sw_txq \
    queue_scan_result open_transition_bss owe_transition_bss evict_or_count scan_cmd_build_default_list recv_disconnect queue_assoc_reply recv_action recv_probe \
    reset_associated_node start_node_timer stop_timer update_ht_operation vendor_notify mac_timer; do
    source_callers+=(--source-caller "$caller")
done
# The six scan bodies retail scan_parse_beacon called as file-local clones are traced C helpers
# without registry members of their own; the audit checks each retail clone is gone.
scan_helpers=(--helper scan_add_ssid=scan_add_ssid.isra.0 --helper scan_add_ssid_do=scan_add_ssid_do.constprop.0
              --helper scan_send_probe --helper scan_add_owe_channel --helper scan_owe_trans_bssid_valid
              --helper scan_parse_owe_opclass_chan=scan_parse_owe_opclass_chan.constprop.0.isra.0)
python3 -B tools/leaf-campaign/audit.py "$out/removed" "${audit_symbols[@]}" "${source_callers[@]}" "${scan_helpers[@]}" \
    > "$out/link-audit.json"
# The retained observations (evidence/c3-rust-03) are bodies a Rust-port image reached: they bind
# only images that select Rust ports (C3_RUST_HELPERS). A C image need not reach them.
audit_capture() {
    traces=("$1/retail-serial.log" "$1/source-serial.log")
    for check in verify-getter-pilot.py verify-free-bss.py; do
        python3 -B "tools/$check" "${traces[@]}"
    done
    if [[ $scan_profiles == ON ]]; then
        python3 -B tools/verify-scan-profiles.py "${traces[@]}" --json "$1/scan-profiles.json" > /dev/null
    fi
    if [[ $candidates == ON ]]; then
        python3 -B tools/verify-candidate-workloads.py "${traces[@]}" --json "$1/candidate-workloads.json"
    fi
    if [[ $coverage == ON ]]; then
        python3 -B tools/coverage_report.py "$out/removed/c3_diagnostic.elf" "${traces[1]}" \
            --output "$1/coverage.json"
    fi
    # Each round must reach all seven complete scan bodies from linked callers. The OWE helpers
    # need the rig's OWE-transition pair; a round without it records them as skipped.
    reached=(--require-reached scan_parse_beacon=sta_recv_mgmt --require-reached scan_add_ssid
             --require-reached scan_add_ssid_do --require-reached scan_send_probe=scan_op_start)
    if [[ $scan_profiles == ON && -n $C3_OWE_OPEN_SSID ]] &&
            python3 -c 'import json,sys; sys.exit(not json.load(open(sys.argv[1])).get("owe_pair"))' "$1/run.json"; then
        reached+=(--require-reached scan_owe_trans_bssid_valid=open_transition_bss,owe_transition_bss
                  --require-reached scan_parse_owe_opclass_chan --require-reached scan_add_owe_channel)
    else
        echo "OWE helper reach requirements skipped in $1: no OWE-transition pair in this round" >&2
    fi
    python3 -B tools/leaf-campaign/audit.py "$out/removed" "${audit_symbols[@]}" \
        --serial "${traces[1]}" "${source_callers[@]}" "${scan_helpers[@]}" "${reached[@]}" \
        $([[ $candidates == ON ]] && echo --observation-caller cand_sta_workloads) \
        $([[ $candidates2 == ON ]] && echo --observation-caller cand2_sta_workloads) \
        $([[ $extra == ON ]] && echo --observation-caller sta_extra_workloads) \
        $([[ -n $rust_helpers ]] && echo --retain-observations evidence/c3-rust-03/link-audit.json) \
        $([[ $softap_client == ON ]] && echo --source-caller recv_assoc) \
        $([[ -n $peer_sta || $espnow_sweep == ON ]] && echo --source-caller mt_set_lmk_impl) \
        $([[ $security != open && $security != transition ]] && echo --not-reached esp_wifi_sta_prof_is_wapi_internal) \
        > "$1/link-audit.json"
}

# C3_AP_TX_POWER_DBM (opt-in, direct board runs only) fixes the test AP card's radio TX power.
if [[ $# == 2 ]]; then
    capture=$(mktemp -d "$out/capture-XXXXXXXX")/board
    python3 -B tools/capture-passive-pair.py --port "$1" --interface "$2" \
        --task "Cumulative Wi-Fi regression" --channel "$channel" --security "$security" --ssid "$ap_ssid" \
        --probe-ssid "$probe_ssid" $([[ $softap_client == ON ]] && echo --softap-client) \
        ${C3_AP_TX_POWER_DBM:+--ap-tx-power "$C3_AP_TX_POWER_DBM"} \
        ${C3_CONSOLE_PORT:+--console-port "$C3_CONSOLE_PORT"} \
        --retail "$out/retail/c3_diagnostic.bin" --source "$out/removed/c3_diagnostic.bin" \
        --restore build/esp32c3_prime.bin --output "$capture"
    audit_capture "$capture"
    echo "Paired capture and caller audit in $capture"
elif [[ ${#boardq[@]} != 0 ]]; then
    status=0
    if [[ -n ${C3_AUDIT_JOB:-} ]]; then
        # Re-audit an already fetched job built from these exact images (no new board run).
        job=$C3_AUDIT_JOB
        python3 -c 'import json,sys; sys.exit(json.load(open(sys.argv[1]))["images"]["source"] != sys.argv[2])' \
            "$(ls "$out/boardq/$job"/rounds/*/run.json | head -1)" "$(sha256sum "$out/removed/c3_diagnostic.bin" | cut -d" " -f1)" ||
            { echo "C3_AUDIT_JOB $job used a different source image" >&2; exit 1; }
        [[ $(python3 -c 'import json,sys; print(json.load(open(sys.argv[1]))["verdict"])' "$out/boardq/$job/result.json") == fail ]] && status=1
    else
        boardq_submit_args
        job=$("${boardq[@]}" "${submit[@]}")
        echo "Queued $job on $C3_RIG"
        "${boardq[@]}" wait "$job" || status=$?
        "${boardq[@]}" fetch "$job" "$out/boardq" > /dev/null
    fi
    result="$out/boardq/$job/result.json"
    audited=0
    while read -r round; do
        audit_capture "$out/boardq/$job/$round"
        audited=$((audited + 1))
    done < <(python3 -c 'import json,sys
for r in json.load(open(sys.argv[1]))["rounds"]:
    if r["valid"] and set(r["outcomes"].values()) == {"passed"}:
        print(r["directory"])' "$result")
    echo "Queued run $job: $(python3 -c 'import json,sys; print(json.load(open(sys.argv[1]))["verdict"])' "$result"), $audited clean round(s) audited, results in $out/boardq/$job"
    exit "$status"
fi
