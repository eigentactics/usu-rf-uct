#!/usr/bin/env bash
# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
# Build the BLE board workload in four controller variants from one source
# (targets/esp32c3/baseline/main/ble_diagnostic.c, C3_BLE_WORKLOAD=ON) and audit link ownership:
#   retail         retail libbtdm_app.a (ROM + IRAM controller)
#   retail-flash   retail libbtdm_app_flash.a (CONFIG_BT_CTRL_RUN_IN_FLASH_ONLY)
#   removed        reconstructed libbtdm_app.a (and every other reconstructed archive)
#   removed-flash  reconstructed libbtdm_app_flash.a
#   removed-romov  removed, plus C3_ROM_OVERRIDE=ON C3_ROM_OVERRIDE_BT=ON: our C also for the
#                  bodies retail runs from mask ROM (evidence/rom-override-02); its
#                  retail comparison build is "retail"
#   retail-romov   retail, plus C3_ROM_OVERRIDE=ON C3_ROM_OVERRIDE_BT=ON: the retail archives' own
#                  copies of those bodies (a diagnostic control for removed-romov)
# and, from ESP-IDF's BLE mesh onoff_server example (C3_BLE_MESH=ON, targets/esp32c3/baseline/sdkconfig.ble-mesh):
#   mesh-retail    retail libble_mesh.a and libbtdm_app.a
#   mesh-removed   reconstructed libble_mesh.a (targets/esp32c3/baseline/main/ble_mesh_helpers) and libbtdm_app.a
#   mesh-lc-retail, mesh-lc-removed   the same with log_compressed/libble_mesh.a
#                  (CONFIG_BLE_MESH_COMPRESSED_LOG_ENABLE, targets/esp32c3/baseline/sdkconfig.ble-mesh-lc)
#   mesh-prov-retail, mesh-prov-removed   IDF's provisioner example with
#                  tools/ble-mesh-prov/cycles.patch (sustained OnOff Set/Get cycles), the peer
#                  for tools/ble-mesh-pair.py (targets/esp32c3/baseline/sdkconfig.ble-mesh-prov)
#   mesh-ctrl-only, mesh-lc-ctrl-only   diagnostics: onoff_server (IRAM controller, or flash-only with
#                  log compression) with every reconstructed archive except libble_mesh.a, which stays
#                  retail (C3_BLE_MESH_RETAIL); not audited (they link retail mesh code)
# Usage: tools/check-ble-workload.sh [VARIANT...]   (default: the four GATT variants)
# C3_COVERAGE=ON (with C3_COVERAGE_ARCHIVES, e.g. "rom-override;rom-override-bt") instruments those
# sources and links rom-override/app_coverage.c, which prints COVER lines for coverage_report.py.
# C3_BLE_COV_SHARDS=N (with C3_COVERAGE=ON): each reconstructed variant is built N times instead,
# <variant>-cov<K>of<N>, the K-th instrumenting shard K of libbtdm_app.a's reconstructed sources
# (coverage_sources.py libbtdm_app.a@K/N; romov variants also rom-override-bt@K/N), plus
# C3_COVERAGE_ARCHIVES only when it is set: the controller's C runs from IRAM, and the hooks of all of it do not fit.
# Shards need C3_BT_HELD_JSON (the coordinator's untracked BT held list): held bodies stay uninstrumented.
# C3_BLE_VHCI=ROUND (opt-in; evidence/c3-snowball-08/libbtdm_app/ROUNDS.md): the GATT variants run
# the VHCI board round ROUND (sweep, dtm, extadv, peradv, conn-central, conn-peripheral;
# targets/esp32c3/baseline/main/ble_vhci_rounds.c) with sdkconfig.ble-vhci (the default host,
# Bluedroid, linked but idle) in place of sdkconfig.ble; C3_BLE_VHCI_PEER=ON builds the peer
# board's looping image for the conn-* rounds. Images land in local/ble-check/vhci-ROUND[-peer]/.
# Each reconstructed (*removed*) variant must pass link_owners.py (no ledger body from retail),
# blob_bytes.py --require-no-code (no retail radio code byte) and placement_audit.py, and then
# tools/graded_built_audit.py (every linked body built from the ledger's source); exit 1 otherwise.
# Each also runs tools/bt_regions.py (against the retail build of the same variant when it is
# built, so list the retail variant first): controller data in retail's ESP-IDF BT regions.
# Images land in local/ble-check/<variant>/c3_diagnostic.bin; run them on a board with
# tools/ble-board-pair.py. Wi-Fi builds are untouched (C3_BLE_WORKLOAD defaults OFF).
set -euo pipefail
cd "$(dirname "$0")/.."
out="$PWD/local/ble-check"
# C3_BLE_VHCI (see the header): validated before anything is built.
ble_vhci=${C3_BLE_VHCI:-}
ble_vhci_peer=${C3_BLE_VHCI_PEER:-OFF}
if [[ -n $ble_vhci && ! $ble_vhci =~ ^(sweep|dtm|extadv|peradv|conn-central|conn-peripheral)$ ]]; then
    echo "C3_BLE_VHCI must be one of sweep dtm extadv peradv conn-central conn-peripheral" >&2
    exit 2
fi
[[ $ble_vhci_peer == ON || $ble_vhci_peer == OFF ]] || { echo "C3_BLE_VHCI_PEER must be ON or OFF" >&2; exit 2; }
if [[ $ble_vhci_peer == ON && $ble_vhci != conn-* ]]; then
    echo "C3_BLE_VHCI_PEER=ON needs C3_BLE_VHCI=conn-central or conn-peripheral" >&2
    exit 2
fi
if [[ -n $ble_vhci ]]; then
    out+="/vhci-$ble_vhci"
    [[ $ble_vhci_peer == ON ]] && out+="-peer"
fi
cov_shards=${C3_BLE_COV_SHARDS:-}
if [[ -n $cov_shards ]]; then
    if [[ ! $cov_shards =~ ^[1-9][0-9]?$ || ${C3_COVERAGE:-OFF} != ON ]]; then
        echo "C3_BLE_COV_SHARDS must be 1-99 and needs C3_COVERAGE=ON" >&2
        exit 2
    fi
    # The coordinator's BT held list (untracked): its bodies stay uninstrumented in every shard
    # (coverage_sources.py held=PATH), so no shard can record reach for them.
    if [[ -z ${C3_BT_HELD_JSON:-} || ! -f ${C3_BT_HELD_JSON:-} ]]; then
        echo "C3_BLE_COV_SHARDS needs C3_BT_HELD_JSON, the coordinator's BT held list (a file outside the repository)" >&2
        exit 2
    fi
fi
mkdir -p "$out"
variants=("$@")
[[ ${#variants[@]} == 0 ]] && variants=(retail retail-flash removed removed-flash)
registry=$(python3 -B tools/leaf-campaign/integration_targets.py)
mapfile -t symbols <<< "$registry"
selection=$(IFS=';'; echo "${symbols[*]}")
# Archive-out (tools/archive-out/archives.py): every archive marked 'out', plus C3_ARCHIVE_OUT,
# minus C3_ARCHIVE_IN (debugging only), is left out of the reconstructed variants' link.
archive_out_default=$(python3 -B tools/archive-out/archives.py out-list)
# C3_BLE_TX_DBM: the controller's default TX power level for every variant, one of the Kconfig
# levels -24..0 dBm; unset means 0 dBm (the sdkconfig default would be +9 dBm). Never above 0.
# Selected by a last layered defaults fragment and checked in the built sdkconfig; a mismatch
# stops the script before any image can be flashed.
ble_tx=${C3_BLE_TX_DBM:-0}
if [[ ! $ble_tx =~ ^(0|-(24|21|18|15|12|9|6|3))$ ]]; then
    echo "C3_BLE_TX_DBM must be one of -24 -21 -18 -15 -12 -9 -6 -3 0" >&2
    exit 2
fi
ble_tx_option="CONFIG_BT_CTRL_DFT_TX_POWER_LEVEL_N${ble_tx#-}"
# C3_BLE_SMP=ON (opt-in, evidence/c3-reach-04): NimBLE security in the GATT variants, so the C3
# peer's RICH check can pair (just works, no bonding) and encrypt the link. Checked like the TX level.
ble_smp=${C3_BLE_SMP:-OFF}
[[ $ble_smp == ON || $ble_smp == OFF ]] || { echo "C3_BLE_SMP must be ON or OFF" >&2; exit 2; }
# C3_BLE_HCI_REACH=ON (opt-in): the GATT variants run a radio-free HCI command sweep after the exchange
# (targets/esp32c3/baseline/main/ble_reach_hci.c); tools/ble-board-pair.py compares its lines.
ble_hci_reach=${C3_BLE_HCI_REACH:-OFF}
[[ $ble_hci_reach == ON || $ble_hci_reach == OFF ]] || { echo "C3_BLE_HCI_REACH must be ON or OFF" >&2; exit 2; }
# C3_BLE_HCI_P256=ON (opt-in, with C3_BLE_HCI_REACH): the sweep also sends the controller's P-256 commands.
ble_hci_p256=${C3_BLE_HCI_P256:-OFF}
[[ $ble_hci_p256 == ON || $ble_hci_p256 == OFF ]] || { echo "C3_BLE_HCI_P256 must be ON or OFF" >&2; exit 2; }
# C3_BLE_ADV_ONLY=ON (opt-in, evidence/c3-snowball-01): the GATT variants advertise for a fixed time
# and finish without a host peer (run them with tools/ble-board-pair.py --adv-only).
ble_adv_only=${C3_BLE_ADV_ONLY:-OFF}
[[ $ble_adv_only == ON || $ble_adv_only == OFF ]] || { echo "C3_BLE_ADV_ONLY must be ON or OFF" >&2; exit 2; }
# C3_BLE_HWCCA=ON (opt-in, evidence/c3-snowball-01): layer sdkconfig.ble-hwcca (hardware-triggered
# BLE CCA) on every variant; checked in the built sdkconfig like the TX level.
ble_hwcca=${C3_BLE_HWCCA:-OFF}
[[ $ble_hwcca == ON || $ble_hwcca == OFF ]] || { echo "C3_BLE_HWCCA must be ON or OFF" >&2; exit 2; }
# C3_ESPNOW_LOCAL=ON (opt-in, evidence/c3-snowball-02-reach): the GATT variants run the local ESP-NOW
# peer-table workload instead of BLE (Wi-Fi STA on channel 1 at <= 10 dBm, no ESP-NOW send); run
# them with tools/ble-board-pair.py --adv-only --pass-marker espnow_local.
espnow_local=${C3_ESPNOW_LOCAL:-OFF}
[[ $espnow_local == ON || $espnow_local == OFF ]] || { echo "C3_ESPNOW_LOCAL must be ON or OFF" >&2; exit 2; }
# C3_WAPI_LOCAL=ON (opt-in, evidence/c3-snowball-04): layer sdkconfig.wapi (CONFIG_ESP_WIFI_WAPI_PSK)
# on every variant, checked in the built sdkconfig, and run the WAPI-PSK station workload instead of
# BLE (Wi-Fi STA on channel 1 at <= 10 dBm, one scan and one connect to the bench's throwaway SSID);
# run them with tools/ble-board-pair.py --adv-only --pass-marker wapi_local.
wapi_local=${C3_WAPI_LOCAL:-OFF}
[[ $wapi_local == ON || $wapi_local == OFF ]] || { echo "C3_WAPI_LOCAL must be ON or OFF" >&2; exit 2; }
# C3_PHY_LOCAL=ON (opt-in, evidence/c3-snowball-05): layer sdkconfig.phy (CONFIG_ESP_WIFI_CSI_ENABLED),
# checked in the built sdkconfig, and run the local PHY workload instead of BLE (Wi-Fi STA on
# channel 1 at <= 10 dBm, antenna and CSI APIs, one passive scan, no connect); run them with
# tools/ble-board-pair.py --adv-only --pass-marker phy_local.
phy_local=${C3_PHY_LOCAL:-OFF}
[[ $phy_local == ON || $phy_local == OFF ]] || { echo "C3_PHY_LOCAL must be ON or OFF" >&2; exit 2; }
# C3_CERT_LOCAL=ON (opt-in, evidence/c3-cert-01): run the cert-test start-up workload instead of BLE
# (esp_phy_rftest_init as in ESP-IDF's examples/phy/cert_test, Wi-Fi TX cap 10 dBm set and read back,
# no TX command); needs the non-default CONFIG_ESP_PHY_ENABLE_CERT_TEST=y, checked in the built
# sdkconfig. Run them with tools/ble-board-pair.py --adv-only --pass-marker cert_local.
cert_local=${C3_CERT_LOCAL:-OFF}
[[ $cert_local == ON || $cert_local == OFF ]] || { echo "C3_CERT_LOCAL must be ON or OFF" >&2; exit 2; }
# C3_CERT_STEPS (with C3_CERT_LOCAL=ON): a ";" list of extra steps after init, from cfg (configuration
# calls), rx (Wi-Fi RX), blerx (BLE RX) and tx (one bounded Wi-Fi TX burst); or "ref" alone, a retail-only
# esp_wifi 10 dBm probe-request reference image for the TX power check (ble_cert_local.c).
cert_steps=${C3_CERT_STEPS:-}
if [[ $cert_steps != ref ]]; then
    IFS=';' read -r -a cert_items <<< "$cert_steps"
    for item in "${cert_items[@]}"; do
        [[ $item =~ ^(cfg|rx|blerx|tx)$ ]] || { echo "C3_CERT_STEPS: unknown step '$item' (cfg, rx, blerx, tx; or ref alone)" >&2; exit 2; }
    done
fi
[[ -z $cert_steps || $cert_local == ON ]] || { echo "C3_CERT_STEPS needs C3_CERT_LOCAL=ON" >&2; exit 2; }
# C3_SAR2_PROBE=ON (opt-in, evidence/c3-snowball-08/libphy; needs C3_COVERAGE=ON and a -romov variant):
# link tools/rom-override/sar2_probe.c, which prints "SAR2 field=0x.. fallback=.." for the first
# rom1_phy_i2c_init1 call (the ADC_SAR2_INITIAL_CODE HIGH field, and whether rom_i2c_sar2_init_code ran).
sar2_probe=${C3_SAR2_PROBE:-OFF}
[[ $sar2_probe == ON || $sar2_probe == OFF ]] || { echo "C3_SAR2_PROBE must be ON or OFF" >&2; exit 2; }
# Coverage shards: each reconstructed variant becomes <variant>-cov<K>of<N>, K = 1..N.
builds=()
for variant in "${variants[@]}"; do
    if [[ -n $cov_shards && $variant == *removed* ]]; then
        for ((k = 1; k <= cov_shards; k++)); do builds+=("$variant-cov${k}of$cov_shards"); done
    else
        builds+=("$variant")
    fi
done
failed=()
for build in "${builds[@]}"; do
    variant=${build%-cov*}
    build_dir="$out/$build"
    coverage_archives=${C3_COVERAGE_ARCHIVES:-libnet80211.a}
    if [[ $build != "$variant" ]]; then
        # Only the shard, unless C3_COVERAGE_ARCHIVES names more (its libnet80211.a default would
        # instrument Wi-Fi code these images never start).
        shard=${build#"$variant"-cov}; shard=${shard/of//}
        coverage_archives="${C3_COVERAGE_ARCHIVES:+$C3_COVERAGE_ARCHIVES;}libbtdm_app.a@$shard;held=$C3_BT_HELD_JSON"
        [[ $variant == *romov* ]] && coverage_archives+=";rom-override-bt@$shard"
    fi
    if [[ -n $ble_vhci && $variant == mesh* ]]; then
        echo "C3_BLE_VHCI does not apply to the mesh variants" >&2
        exit 2
    fi
    ble_layer="$PWD/targets/esp32c3/baseline/sdkconfig.ble"
    [[ -n $ble_vhci ]] && ble_layer="$PWD/targets/esp32c3/baseline/sdkconfig.ble-vhci"
    defaults="$PWD/targets/esp32c3/baseline/sdkconfig.defaults;$ble_layer"
    helpers=
    mesh=OFF
    mesh_main=
    mesh_retail=OFF
    extra=(-D C3_ROM_OVERRIDE=OFF -D C3_ROM_OVERRIDE_BT=OFF)
    case $variant in
        retail) ;;
        retail-romov) extra=(-D C3_ROM_OVERRIDE=ON -D C3_ROM_OVERRIDE_BT=ON) ;;
        retail-flash) defaults+=";$PWD/targets/esp32c3/baseline/sdkconfig.ble-flash" ;;
        removed) helpers=$selection ;;
        removed-romov) helpers=$selection; extra=(-D C3_ROM_OVERRIDE=ON -D C3_ROM_OVERRIDE_BT=ON) ;;
        removed-flash) defaults+=";$PWD/targets/esp32c3/baseline/sdkconfig.ble-flash"; helpers=$selection ;;
        mesh-retail) defaults="$PWD/targets/esp32c3/baseline/sdkconfig.defaults;$PWD/targets/esp32c3/baseline/sdkconfig.ble-mesh"; mesh=ON ;;
        mesh-removed) defaults="$PWD/targets/esp32c3/baseline/sdkconfig.defaults;$PWD/targets/esp32c3/baseline/sdkconfig.ble-mesh"; mesh=ON
                      helpers=$selection ;;
        mesh-lc-retail) defaults="$PWD/targets/esp32c3/baseline/sdkconfig.defaults;$PWD/targets/esp32c3/baseline/sdkconfig.ble-mesh"
                        defaults+=";$PWD/targets/esp32c3/baseline/sdkconfig.ble-mesh-lc"; mesh=ON ;;
        mesh-lc-removed) defaults="$PWD/targets/esp32c3/baseline/sdkconfig.defaults;$PWD/targets/esp32c3/baseline/sdkconfig.ble-mesh"
                         defaults+=";$PWD/targets/esp32c3/baseline/sdkconfig.ble-mesh-lc"; mesh=ON; helpers=$selection ;;
        mesh-ctrl-only) defaults="$PWD/targets/esp32c3/baseline/sdkconfig.defaults;$PWD/targets/esp32c3/baseline/sdkconfig.ble-mesh"; mesh=ON
                        helpers=$selection; mesh_retail=ON ;;
        mesh-lc-ctrl-only) defaults="$PWD/targets/esp32c3/baseline/sdkconfig.defaults;$PWD/targets/esp32c3/baseline/sdkconfig.ble-mesh"
                           defaults+=";$PWD/targets/esp32c3/baseline/sdkconfig.ble-mesh-lc"; mesh=ON; helpers=$selection; mesh_retail=ON ;;
        mesh-prov-retail|mesh-prov-removed)
            defaults="$PWD/targets/esp32c3/baseline/sdkconfig.defaults;$PWD/targets/esp32c3/baseline/sdkconfig.ble-mesh;$PWD/targets/esp32c3/baseline/sdkconfig.ble-mesh-prov"
            mesh=ON
            [[ $variant == *removed ]] && helpers=$selection
            # Provision only the bench's own boards (allowlist.patch): C3_MESH_ALLOW lists their BT
            # addresses ("aa:bb:cc:dd:ee:ff;..."), from the environment so none is committed.
            mesh_allow=$(tr 'A-F;' 'a-f,' <<< "${C3_MESH_ALLOW:-}" | tr -d ':')
            if [[ ! $mesh_allow =~ ^[0-9a-f]{12}(,[0-9a-f]{12})*$ ]]; then
                echo "$variant: set C3_MESH_ALLOW to the bench boards' BT addresses (aa:bb:cc:dd:ee:ff;...)" >&2
                exit 2
            fi
            mesh_main="$out/mesh-prov-src/main.c"
            mkdir -p "$out/mesh-prov-src"
            patch -s -o "$mesh_main.cycles" "$IDF_PATH/examples/bluetooth/esp_ble_mesh/provisioner/main/main.c" \
                tools/ble-mesh-prov/cycles.patch
            patch -s -o "$mesh_main.allow" "$mesh_main.cycles" tools/ble-mesh-prov/allowlist.patch
            { echo "#define C3_MESH_ALLOW \"$mesh_allow\""; cat "$mesh_main.allow"; } > "$mesh_main.new"
            rm -f "$mesh_main.cycles" "$mesh_main.allow"
            # Keep the timestamp when unchanged so a rebuild stays incremental.
            cmp -s "$mesh_main.new" "$mesh_main" && rm "$mesh_main.new" || mv "$mesh_main.new" "$mesh_main" ;;
        *) echo "unknown variant $variant" >&2; exit 2 ;;
    esac
    # C3_WRAP_TRACE_DIR (opt-in, tools/wrap_trace.py): the trace route, reconstructed variants only.
    wrap_trace=
    if [[ -n $helpers && $mesh_retail == OFF ]]; then wrap_trace=${C3_WRAP_TRACE_DIR:-}; fi
    # Archive-out (tools/archive-out/archive_out.cmake): reconstructed variants only.
    archive_out=
    if [[ -n $helpers && $mesh_retail == OFF ]]; then archive_out=$archive_out_default; fi
    mkdir -p "$build_dir"
    echo "$ble_tx_option=y" > "$build_dir/sdkconfig.ble-tx"
    [[ $ble_smp == ON ]] && echo "CONFIG_BT_NIMBLE_SECURITY_ENABLE=y" >> "$build_dir/sdkconfig.ble-tx"
    defaults+=";$build_dir/sdkconfig.ble-tx"
    [[ $ble_hwcca == ON ]] && defaults+=";$PWD/targets/esp32c3/baseline/sdkconfig.ble-hwcca"
    [[ $wapi_local == ON ]] && defaults+=";$PWD/targets/esp32c3/baseline/sdkconfig.wapi"
    [[ $phy_local == ON ]] && defaults+=";$PWD/targets/esp32c3/baseline/sdkconfig.phy"
    # A fresh sdkconfig each time so the layered defaults always apply.
    rm -f "$build_dir/sdkconfig"
    idf.py -C targets/esp32c3/baseline -B "$build_dir" -D "SDKCONFIG=$build_dir/sdkconfig" \
        -D "SDKCONFIG_DEFAULTS=$defaults" -D C3_BLE_WORKLOAD=ON -D "C3_BLE_VARIANT=$variant" -D "C3_BLE_MESH=$mesh" -D "C3_BLE_MESH_MAIN=$mesh_main" -D "C3_BLE_MESH_RETAIL=$mesh_retail" \
        -D C3_GETTER_PILOT=OFF -D C3_BULK_SCAN_API=OFF -D C3_QUEUE_WRAPPERS=OFF -D C3_RATE_PROBE=OFF \
        -D C3_FREE_BSS_PROBE=OFF -D C3_CLEAR_BSS_PROBE=OFF -D C3_FREE_BSS_SOURCE= -D C3_CLEAR_BSS_SOURCE= \
        -D "C3_COVERAGE=${C3_COVERAGE:-OFF}" -D "C3_COVERAGE_ARCHIVES=$coverage_archives" -D "C3_BLE_VHCI=$ble_vhci" -D "C3_BLE_VHCI_PEER=$ble_vhci_peer" -D C3_LINK_GROUP=ON -D "C3_RATE_HELPERS=$helpers" \
        -D "C3_DATA_DROP_PENDING=${C3_DATA_DROP_PENDING:-OFF}" -D "C3_ARCHIVE_OUT=$archive_out" -D "C3_WRAP_TRACE_DIR=$wrap_trace" -D "C3_BLE_HCI_REACH=$ble_hci_reach" -D "C3_BLE_HCI_P256=$ble_hci_p256" -D "C3_BLE_ADV_ONLY=$ble_adv_only" -D "C3_ESPNOW_LOCAL=$espnow_local" -D "C3_WAPI_LOCAL=$wapi_local" -D "C3_PHY_LOCAL=$phy_local" -D "C3_CERT_LOCAL=$cert_local" -D "C3_CERT_STEPS=$cert_steps" -D "C3_SAR2_PROBE=$sar2_probe" "${extra[@]}" build
    if [[ $ble_smp == ON ]] && ! grep -qx "CONFIG_BT_NIMBLE_SECURITY_ENABLE=y" "$build_dir/sdkconfig"; then
        echo "$variant: C3_BLE_SMP=ON but $build_dir/sdkconfig does not enable NimBLE security" >&2
        rm -f "$build_dir/c3_diagnostic.bin"
        exit 1
    fi
    if [[ $ble_hwcca == ON ]] && ! grep -qx "CONFIG_BT_BLE_CCA_MODE=1" "$build_dir/sdkconfig"; then
        echo "$variant: C3_BLE_HWCCA=ON but $build_dir/sdkconfig does not set CONFIG_BT_BLE_CCA_MODE=1 (hardware CCA)" >&2
        rm -f "$build_dir/c3_diagnostic.bin"
        exit 1
    fi
    if [[ $wapi_local == ON ]] && ! grep -qx "CONFIG_ESP_WIFI_WAPI_PSK=y" "$build_dir/sdkconfig"; then
        echo "$variant: C3_WAPI_LOCAL=ON but $build_dir/sdkconfig does not set CONFIG_ESP_WIFI_WAPI_PSK=y" >&2
        rm -f "$build_dir/c3_diagnostic.bin"
        exit 1
    fi
    if [[ $phy_local == ON ]] && ! grep -qx "CONFIG_ESP_WIFI_CSI_ENABLED=y" "$build_dir/sdkconfig"; then
        echo "$variant: C3_PHY_LOCAL=ON but $build_dir/sdkconfig does not set CONFIG_ESP_WIFI_CSI_ENABLED=y" >&2
        rm -f "$build_dir/c3_diagnostic.bin"
        exit 1
    fi
    if [[ $cert_local == ON ]] && ! grep -qx "CONFIG_ESP_PHY_ENABLE_CERT_TEST=y" "$build_dir/sdkconfig"; then
        echo "$variant: C3_CERT_LOCAL=ON but $build_dir/sdkconfig does not set CONFIG_ESP_PHY_ENABLE_CERT_TEST=y" >&2
        rm -f "$build_dir/c3_diagnostic.bin"
        exit 1
    fi
    if [[ -n $ble_vhci ]] && { ! grep -qx "CONFIG_BT_BLUEDROID_ENABLED=y" "$build_dir/sdkconfig" ||
                               grep -qx "CONFIG_BT_NIMBLE_ENABLED=y" "$build_dir/sdkconfig"; }; then
        echo "$variant: C3_BLE_VHCI needs the default host (Bluedroid) and no NimBLE in $build_dir/sdkconfig" >&2
        rm -f "$build_dir/c3_diagnostic.bin"
        exit 1
    fi
    if ! grep -qx "$ble_tx_option=y" "$build_dir/sdkconfig"; then
        echo "$variant: $build_dir/sdkconfig does not select $ble_tx_option; refusing to continue" >&2
        rm -f "$build_dir/c3_diagnostic.bin"
        exit 1
    fi
    # The layered defaults must have taken (Kconfig drops an option whose dependency is off).
    if [[ $variant == mesh* ]] && ! grep -q '^CONFIG_BLE_MESH_V11_SUPPORT=y$' "$build_dir/sdkconfig"; then
        failed+=("$variant: CONFIG_BLE_MESH_V11_SUPPORT not set, so libble_mesh.a is not linked")
    fi
    if [[ $variant == mesh-prov* ]] && ! grep -q '^CONFIG_BLE_MESH_PROVISIONER=y$' "$build_dir/sdkconfig"; then
        failed+=("$variant: CONFIG_BLE_MESH_PROVISIONER not set")
    fi
    if [[ $variant == mesh-lc* ]] && ! grep -q '^CONFIG_BLE_MESH_COMPRESSED_LOG_ENABLE=y$' "$build_dir/sdkconfig"; then
        failed+=("$variant: CONFIG_BLE_MESH_COMPRESSED_LOG_ENABLE not set, so log_compressed/libble_mesh.a is not linked")
    fi
    if [[ -z $helpers || $mesh_retail == ON ]]; then
        python3 -B tools/link_owners.py "$build_dir" --json "$build_dir/link-owners.json" > /dev/null || true
        python3 -B bench/app-ab/blob_bytes.py "$build_dir" --json "$build_dir/blob-bytes.json" | grep -v '^  CODE'
        continue
    fi
    # Reconstructed variants: every linked ledger body from the C, no retail code byte from any
    # radio archive (only retail data/rodata/bss members remain), and retail's IRAM/flash placement.
    echo "audits: $build"
    python3 -B tools/link_owners.py "$build_dir" --json "$build_dir/link-owners.json" | grep -v '^  IDF' ||
        failed+=("$build link_owners")
    python3 -B bench/app-ab/blob_bytes.py "$build_dir" --json "$build_dir/blob-bytes.json" --require-no-code ||
        failed+=("$build blob_bytes")
    python3 -B tools/placement_audit.py "$build_dir" --json "$build_dir/placement.json" ||
        failed+=("$build placement")
    if [[ -n $archive_out ]]; then
        IFS=';' read -r -a out_archives <<< "$archive_out"
        python3 -B bench/app-ab/blob_bytes.py "$build_dir" --require-out "${out_archives[@]}" \
            --json "$build_dir/archive-out.json" || failed+=("$build archive-out")
    fi
    # C definitions of retail data objects (data_entries) must match retail byte for byte and
    # relocation for relocation; the retail build of the same variant, if built, checks placement.
    retail_dir="$out/${variant/removed/retail}"
    [[ $variant == removed-romov ]] && retail_dir="$out/retail"
    python3 -B tools/data_verify.py "$build_dir" --quiet --json "$build_dir/data-verify.json" \
        $([[ -f $retail_dir/c3_diagnostic.elf ]] && echo --retail "$retail_dir") | grep -v '^  RETAIL-DATA' ||
        failed+=("$build data_verify")
    # The BT SURROUND regions esp_bt_controller_mem_release()/esp_bt_mem_release() free: every
    # retail controller data object in retail's region, nothing else inside a freed range.
    if [[ -f $retail_dir/c3_diagnostic.elf ]]; then
        python3 -B tools/bt_regions.py "$build_dir" --retail "$retail_dir" --json "$build_dir/bt-regions.json" ||
            failed+=("$build bt_regions")
    else
        python3 -B tools/bt_regions.py "$build_dir" --json "$build_dir/bt-regions.json" ||
            failed+=("$build bt_regions")
    fi
done
# Every reconstructed variant must compile and link the source the ledger grades: for the flash
# build that is btdm_flash_helpers/NAME.c where one exists (bugs #45-#47 shipped the shared copy).
audited=()
for build in "${builds[@]}"; do
    [[ $build == *removed* ]] && audited+=("$out/$build")
done
if [[ ${#audited[@]} != 0 ]]; then
    python3 -B tools/graded_built_audit.py "${audited[@]}" --json "$out/graded-built.json"
fi
if [[ ${#failed[@]} != 0 ]]; then
    printf 'FAIL %s\n' "${failed[@]}" >&2
    exit 1
fi
