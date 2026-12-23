# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: Apache-2.0
if(C3_BLE_WORKLOAD)
    # BLE board workload (Wi-Fi never started); see ble_diagnostic.c.
    # The component requirement scan runs without the cache, so it always records the
    # Wi-Fi diagnostic's requirements; take the BLE ones as link dependencies instead.
    set(ble_fragments "")
    if(C3_RATE_HELPERS)
        set(ble_fragments "btdm_iram.lf")
        # C3_ROM_OVERRIDE_BT (integration.cmake): the ROM-bound controller bodies' C goes to IRAM too.
        if(C3_ROM_OVERRIDE AND C3_ROM_OVERRIDE_BT AND (NOT DEFINED C3_ROM_OVERRIDE_IRAM OR C3_ROM_OVERRIDE_IRAM))
            set(ble_fragments "btdm_iram_rom_override.lf")
        endif()
    endif()
    if(C3_BLE_MESH)
        # BLE mesh workload: ESP-IDF's own onoff_server example (pinned v6.1.1), unmodified,
        # with its example_init helper. It links libble_mesh.a, which the removed variants
        # replace with targets/esp32c3/baseline/main/ble_mesh_helpers (integration.cmake, CONFIG_BLE_MESH_V11_SUPPORT).
        set(mesh_example "$ENV{IDF_PATH}/examples/bluetooth/esp_ble_mesh")
        if(C3_BLE_MESH_MAIN)
            # Another mesh example's main.c on the same stack (the mesh-prov variants: IDF's
            # provisioner with tools/ble-mesh-prov/cycles.patch, staged by check-ble-workload.sh).
            idf_component_register(SRCS "${C3_BLE_MESH_MAIN}"
                                        "${mesh_example}/common_components/example_init/ble_mesh_example_init.c"
                                   INCLUDE_DIRS "${mesh_example}/common_components/example_init"
                                   PRIV_REQUIRES bt esp_timer nvs_flash
                                   LDFRAGMENTS ${ble_fragments})
            target_link_libraries(${COMPONENT_LIB} PRIVATE idf::bt idf::nvs_flash)
            return()
        endif()
        idf_component_register(SRCS "${mesh_example}/onoff_models/onoff_server/main/main.c"
                                    "${mesh_example}/onoff_models/onoff_server/main/board.c"
                                    "${mesh_example}/common_components/example_init/ble_mesh_example_init.c"
                               INCLUDE_DIRS "${mesh_example}/onoff_models/onoff_server/main"
                                            "${mesh_example}/common_components/example_init"
                               PRIV_REQUIRES bt esp_driver_gpio nvs_flash
                               LDFRAGMENTS ${ble_fragments})
        target_link_libraries(${COMPONENT_LIB} PRIVATE idf::bt idf::nvs_flash)
        return()
    endif()
    if(C3_BLE_VHCI)
        # VHCI board rounds (ble_vhci_rounds.c): the default host linked but idle, the app drives the
        # controller through esp_vhci_host_send_packet. C3_BLE_VHCI names the round.
        set(vhci_rounds sweep dtm extadv peradv conn-central conn-peripheral)
        list(FIND vhci_rounds "${C3_BLE_VHCI}" vhci_round)
        if(vhci_round LESS 0)
            message(FATAL_ERROR "C3_BLE_VHCI=${C3_BLE_VHCI}: expected one of ${vhci_rounds}")
        endif()
        math(EXPR vhci_round "${vhci_round} + 1")
        idf_component_register(SRCS "ble_vhci_rounds.c"
                               PRIV_REQUIRES bt esp_hw_support nvs_flash
                               LDFRAGMENTS ${ble_fragments})
        target_link_libraries(${COMPONENT_LIB} PRIVATE idf::bt idf::nvs_flash)
        target_compile_definitions(${COMPONENT_LIB} PRIVATE "C3_BLE_VARIANT=\"${C3_BLE_VARIANT}\""
                                   "C3_BLE_VHCI_ROUND=${vhci_round}"
                                   $<$<BOOL:${C3_BLE_VHCI_PEER}>:C3_BLE_VHCI_PEER=1>)
        return()
    endif()
    set(ble_sources "ble_diagnostic.c")
    if(C3_BLE_HCI_REACH)
        list(APPEND ble_sources "ble_reach_hci.c")
    endif()
    set(ble_requires bt esp_hw_support nvs_flash)
    if(C3_ESPNOW_LOCAL)
        list(APPEND ble_sources "ble_espnow_local.c")
        list(APPEND ble_requires esp_wifi esp_event)
        if(C3_RATE_HELPERS)
            # Starting Wi-Fi links the reconstructed scan code, which calls these two libnet80211
            # bodies; their ledger sources are these files (the Wi-Fi diagnostic adds them too).
            list(APPEND ble_sources "free_bss_info.c" "clear_bss_queue.c")
        endif()
    endif()
    if(C3_PHY_LOCAL)
        list(APPEND ble_sources "ble_phy_local.c")
        list(APPEND ble_requires esp_wifi esp_event esp_phy)
        if(C3_RATE_HELPERS AND NOT C3_ESPNOW_LOCAL AND NOT C3_WAPI_LOCAL)
            # As for C3_ESPNOW_LOCAL: starting Wi-Fi links these two reconstructed libnet80211 bodies.
            list(APPEND ble_sources "free_bss_info.c" "clear_bss_queue.c")
        endif()
    endif()
    if(C3_CERT_LOCAL)
        list(APPEND ble_sources "ble_cert_local.c")
        list(APPEND ble_requires esp_phy)
        if("ref" IN_LIST C3_CERT_STEPS)
            if(C3_RATE_HELPERS)
                message(FATAL_ERROR "C3_CERT_STEPS=ref is a retail-only reference image")
            endif()
            list(APPEND ble_requires esp_wifi esp_event)
        endif()
    endif()
    if(C3_WAPI_LOCAL)
        list(APPEND ble_sources "ble_wapi_local.c")
        list(APPEND ble_requires esp_wifi esp_event)
        if(C3_RATE_HELPERS AND NOT C3_ESPNOW_LOCAL)
            # As for C3_ESPNOW_LOCAL: starting Wi-Fi links these two reconstructed libnet80211 bodies.
            list(APPEND ble_sources "free_bss_info.c" "clear_bss_queue.c")
        endif()
    endif()
    idf_component_register(SRCS ${ble_sources}
                           PRIV_REQUIRES ${ble_requires}
                           LDFRAGMENTS ${ble_fragments})
    target_link_libraries(${COMPONENT_LIB} PRIVATE idf::bt idf::nvs_flash)
    target_compile_definitions(${COMPONENT_LIB} PRIVATE "C3_BLE_VARIANT=\"${C3_BLE_VARIANT}\""
                               $<$<BOOL:${C3_BLE_HCI_REACH}>:C3_BLE_HCI_REACH=1>
                               $<$<BOOL:${C3_BLE_HCI_P256}>:C3_BLE_HCI_P256=1>
                               $<$<BOOL:${C3_BLE_ADV_ONLY}>:C3_BLE_ADV_ONLY=1>
                               $<$<BOOL:${C3_ESPNOW_LOCAL}>:C3_ESPNOW_LOCAL=1>
                               $<$<BOOL:${C3_WAPI_LOCAL}>:C3_WAPI_LOCAL=1>
                               $<$<BOOL:${C3_PHY_LOCAL}>:C3_PHY_LOCAL=1>
                               $<$<BOOL:${C3_CERT_LOCAL}>:C3_CERT_LOCAL=1>)
    foreach(step IN ITEMS cfg rx blerx tx ref)
        if(C3_CERT_LOCAL AND step IN_LIST C3_CERT_STEPS)
            string(TOUPPER "${step}" step_upper)
            target_compile_definitions(${COMPONENT_LIB} PRIVATE "C3_CERT_${step_upper}=1")
        endif()
    endforeach()
    return()
endif()
idf_component_register(SRCS "diagnostic.c"
                       PRIV_REQUIRES app_update efuse esp_driver_uart esp_event esp_hal_uart esp_hw_support
                                     esp_partition esp_timer esp_wifi openthread spi_flash)
target_compile_definitions(${COMPONENT_LIB} PRIVATE C3_SCAN_CHANNEL=${C3_SCAN_CHANNEL})
string(REPLACE ":" ",0x" c3_ap_bssid_bytes "0x${C3_AP_BSSID}")
target_compile_definitions(${COMPONENT_LIB} PRIVATE
    "C3_AP_SSID=\"${C3_AP_SSID}\"" "C3_PROBE_SSID=\"${C3_PROBE_SSID}\""
    "C3_AP_BSSID_BYTES=${c3_ap_bssid_bytes}"
    "C3_AP_PSK=\"${C3_AP_PSK}\"" "C3_PROBE_PSK=\"${C3_PROBE_PSK}\""
    $<$<BOOL:${C3_COVERAGE}>:C3_COVERAGE> $<$<BOOL:${C3_SOFTAP_CLIENT}>:C3_SOFTAP_CLIENT> $<$<BOOL:${C3_EXTRA_WORKLOADS}>:C3_EXTRA_WORKLOADS>
    $<$<BOOL:${C3_CANDIDATE_WORKLOADS}>:C3_CANDIDATE_WORKLOADS>
    $<$<BOOL:${C3_CANDIDATE2_WORKLOADS}>:C3_CANDIDATE2_WORKLOADS>
    $<$<BOOL:${C3_CANDIDATE3_WORKLOADS}>:C3_CANDIDATE3_WORKLOADS>
    $<$<BOOL:${C3_REACH_WORKLOADS}>:C3_REACH_WORKLOADS>
    $<$<BOOL:${C3_PS_BCAST_PROBE}>:C3_PS_BCAST_PROBE>
    $<$<BOOL:${C3_REACH_HOME_CHANNELS}>:C3_REACH_HOME_CHANNELS>
    $<$<BOOL:${C3_TARGETED_WORKLOADS}>:C3_TARGETED_WORKLOADS>
    $<$<BOOL:${C3_ESPNOW_SWEEP}>:C3_ESPNOW_SWEEP>
    $<$<BOOL:${C3_PS_WORKLOADS}>:C3_PS_WORKLOADS>
    $<$<BOOL:${C3_TXOP_WORKLOADS}>:C3_TXOP_WORKLOADS>
    $<$<BOOL:${C3_DOWNLINK_WORKLOADS}>:C3_DOWNLINK_WORKLOADS>
    $<$<BOOL:${C3_TXOP_SATURATE}>:C3_TXOP_SATURATE>
    $<$<BOOL:${C3_SECURITY_WORKLOADS}>:C3_SECURITY_WORKLOADS>
    $<$<BOOL:${C3_SOFTAP_PMF}>:C3_SOFTAP_PMF>
    $<$<BOOL:${C3_SOFTAP_STAY}>:C3_SOFTAP_STAY>
    $<$<BOOL:${C3_LIGHT_SLEEP}>:C3_LIGHT_SLEEP>)
if(C3_PHY_CAL)
    # nvs_flash.h for the PHY calibration-storage setup (evidence/c3-snowball-08/libphy).
    target_compile_definitions(${COMPONENT_LIB} PRIVATE C3_PHY_CAL $<$<BOOL:${C3_PHY_CAL_ERASE}>:C3_PHY_CAL_ERASE>)
    target_link_libraries(${COMPONENT_LIB} PRIVATE idf::nvs_flash)
elseif(C3_PHY_CAL_ERASE)
    message(FATAL_ERROR "C3_PHY_CAL_ERASE requires C3_PHY_CAL=ON")
endif()
if(C3_MESH_SCENARIOS AND C3_MESH_SCENARIO STREQUAL "qr1")
    target_link_libraries(${COMPONENT_LIB} PRIVATE idf::nvs_flash)  # scenario qr1: Wi-Fi NVS storage
endif()
if(C3_MESH_SCENARIOS)
    string(REPLACE ":" ",0x" c3_scen_id "0x${C3_MESH_SCEN_ID}")
    string(TOUPPER "${C3_MESH_SCENARIO}" c3_scen)
    target_compile_definitions(${COMPONENT_LIB} PRIVATE C3_MESH_SCENARIOS C3_MESH_SCENARIO_${c3_scen}
        "C3_MESH_SCEN_ID_BYTES=${c3_scen_id}" "C3_MESH_SCEN_PSK=\"${C3_MESH_SCEN_PSK}\""
        "C3_MESH_SCEN_ROUTER=\"${C3_MESH_SCEN_ROUTER}\"" C3_MESH_SCEN_TX_DBM=${C3_MESH_SCEN_TX_DBM})
    # Scenarios q, r and s (encrypted ESP-NOW receiver, sender, and receiver joined to a PMF AP) and z5 (SoftAP stations): the other board's station MAC.
    if(C3_MESH_SCENARIO MATCHES "^([qrs]|z5|z8|pq2|qs1|qs2|qr1|qs5|qs5t)$" AND C3_PEER_STA_MAC)
        string(REPLACE ":" ",0x" c3_scen_peer "0x${C3_PEER_STA_MAC}")
        target_compile_definitions(${COMPONENT_LIB} PRIVATE "C3_SCEN_QR_PEER_BYTES=${c3_scen_peer}")
    endif()
    # Scenario qs5t (S5 TX steering): peer R's mesh-AP MAC, to find its RSSI in the pre-start scan.
    if(C3_MESH_SCENARIO STREQUAL "qs5t" AND C3_PEER_AP_MAC)
        string(REPLACE ":" ",0x" c3_scen_r "0x${C3_PEER_AP_MAC}")
        target_compile_definitions(${COMPONENT_LIB} PRIVATE "C3_SCEN_QS5_R_BYTES=${c3_scen_r}")
    endif()
endif()
if(C3_CANDIDATE3_WORKLOADS)
    # esp_wps.h and esp_eap_client.h for the wpa2-hostapd steps.
    target_link_libraries(${COMPONENT_LIB} PRIVATE idf::wpa_supplicant)
    foreach(name IN ITEMS STA AP)
        if(C3_PEER_${name}_MAC)
            string(REPLACE ":" ",0x" bytes "0x${C3_PEER_${name}_MAC}")
            target_compile_definitions(${COMPONENT_LIB} PRIVATE "C3_PEER_${name}_MAC_BYTES=${bytes}")
        endif()
    endforeach()
    if(C3_PEER_MESH)
        # The mesh SoftAP's TX power in quarter dBm: the build's phy_init cap (default 20 dBm).
        if(CONFIG_ESP_PHY_MAX_WIFI_TX_POWER)
            math(EXPR qdbm "${CONFIG_ESP_PHY_MAX_WIFI_TX_POWER} * 4")
        else()
            set(qdbm 80)
        endif()
        target_compile_definitions(${COMPONENT_LIB} PRIVATE C3_PEER_MESH C3_MESH_TX_QDBM=${qdbm})
        if(C3_MESH_CHILDREN GREATER 1)
            target_compile_definitions(${COMPONENT_LIB} PRIVATE C3_MESH_CHILDREN=${C3_MESH_CHILDREN})
        endif()
    endif()
endif()
if(C3_AP_SECURITY)
    string(REPLACE "-" "_" c3_ap_security "${C3_AP_SECURITY}")
    string(TOUPPER "${c3_ap_security}" c3_ap_security)
    target_compile_definitions(${COMPONENT_LIB} PRIVATE "C3_AP_SECURITY_${c3_ap_security}")
endif()
if(C3_SCAN_PROFILES)
    target_compile_definitions(${COMPONENT_LIB} PRIVATE C3_SCAN_PROFILES
        "C3_OWE_OPEN_SSID=\"${C3_OWE_OPEN_SSID}\"" "C3_OWE_SSID=\"${C3_OWE_SSID}\"")
    if(NOT "${C3_OWE_BSSID}" STREQUAL "")
        string(REPLACE ":" ",0x" c3_owe_bssid_bytes "0x${C3_OWE_BSSID}")
        target_compile_definitions(${COMPONENT_LIB} PRIVATE "C3_OWE_BSSID_BYTES=${c3_owe_bssid_bytes}")
    endif()
endif()

if(C3_API_LINK_SMOKE)
    target_sources(${COMPONENT_LIB} PRIVATE api_link_smoke.c)
    target_link_options(${COMPONENT_LIB} INTERFACE "LINKER:--undefined=c3_public_wifi_api")
endif()

if(C3_REPLACE_SCAN_CHECK_HIDDEN)
    # The pilot counts stock-scan calls: scan_check_hidden_pilot.c owns the symbol and calls the
    # unchanged body, renamed here; scan_check_hidden_diag.c is the board self-test against retail.
    target_sources(${COMPONENT_LIB} PRIVATE scan_check_hidden.c scan_check_hidden_diag.c scan_check_hidden_pilot.c)
    set_source_files_properties(scan_check_hidden.c PROPERTIES COMPILE_DEFINITIONS scan_check_hidden=scan_check_hidden_body)
    target_compile_definitions(${COMPONENT_LIB} PRIVATE C3_REPLACE_SCAN_CHECK_HIDDEN)
endif()

if(C3_REPLACE_CHECK_BSS_QUEUE)
    # The pilot counts stock-scan calls: check_bss_queue_pilot.c owns the symbol and calls the
    # unchanged body, renamed here; check_bss_queue_diag.c is the board self-test against retail.
    target_sources(${COMPONENT_LIB} PRIVATE check_bss_queue.c check_bss_queue_diag.c check_bss_queue_pilot.c)
    set_source_files_properties(check_bss_queue.c PROPERTIES COMPILE_DEFINITIONS check_bss_queue=check_bss_queue_body)
    target_compile_definitions(${COMPONENT_LIB} PRIVATE C3_REPLACE_CHECK_BSS_QUEUE)
endif()

if(C3_REPLACE_AP_RECORD)
    target_sources(${COMPONENT_LIB} PRIVATE scan_record.c)
    if(C3_GETTER_PILOT STREQUAL "removed")
        target_sources(${COMPONENT_LIB} PRIVATE scan_getter.c)
    else()
        target_compile_definitions(${COMPONENT_LIB} PRIVATE C3_COMPARE_AP_RECORD)
    endif()
endif()

if(C3_GETTER_PILOT)
    target_sources(${COMPONENT_LIB} PRIVATE scan_getter_probe.c)
    target_compile_definitions(${COMPONENT_LIB} PRIVATE C3_GETTER_PILOT="${C3_GETTER_PILOT}")
endif()

foreach(operation IN ITEMS free clear)
    string(TOUPPER "${operation}" operation_upper)
    if(C3_${operation_upper}_BSS_PROBE)
        target_compile_definitions(${COMPONENT_LIB} PRIVATE C3_${operation_upper}_BSS_PROBE)
    endif()
    if(C3_${operation_upper}_BSS_SOURCE)
        # Stage the submitted bytes under a stable object name for the link audit.
        set(candidate "${CMAKE_CURRENT_BINARY_DIR}/${operation}_bss_candidate.c")
        configure_file("${C3_${operation_upper}_BSS_SOURCE}" "${candidate}" COPYONLY)
        target_sources(${COMPONENT_LIB} PRIVATE "${candidate}")
        target_compile_definitions(${COMPONENT_LIB} PRIVATE C3_REPLACE_${operation_upper}_BSS)
        target_include_directories(${COMPONENT_LIB} PRIVATE "${CMAKE_CURRENT_LIST_DIR}")
    endif()
endforeach()

if(C3_QUEUE_WRAPPERS)
    target_sources(${COMPONENT_LIB} PRIVATE wifi_get_ap_list_process.c wifi_clear_ap_list_process.c)
endif()

if(C3_BULK_SCAN_API)
    target_sources(${COMPONENT_LIB} PRIVATE esp_wifi_scan_get_ap_records.c)
endif()
