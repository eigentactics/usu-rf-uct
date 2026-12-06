# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
# Included at the end of the wrapper project that bench/app-ab/build.sh generates
# from targets/esp32c3/baseline/CMakeLists.txt. targets/esp32c3/baseline/main/CMakeLists.txt adds these scan-queue
# sources to the diagnostic's main component in the "removed" (reconstructed) image;
# an app has its own main, so add them to it here. The diagnostic-only probe
# (scan_getter_probe.c) and its compile definitions are left out.
if(NOT C3_GETTER_PILOT STREQUAL "removed")
    return()
endif()
idf_component_get_property(app_ab_main main COMPONENT_LIB)
set(support "${C3_SUPPORT_DIR}")
target_sources(${app_ab_main} PRIVATE "${support}/scan_record.c" "${support}/scan_getter.c")
foreach(operation IN ITEMS free clear)
    string(TOUPPER "${operation}" operation_upper)
    if(C3_${operation_upper}_BSS_SOURCE)
        # Same staged object name as the diagnostic, so the link audits match.
        set(candidate "${CMAKE_CURRENT_BINARY_DIR}/${operation}_bss_candidate.c")
        configure_file("${C3_${operation_upper}_BSS_SOURCE}" "${candidate}" COPYONLY)
        target_sources(${app_ab_main} PRIVATE "${candidate}")
        target_include_directories(${app_ab_main} PRIVATE "${support}")
    endif()
endforeach()
if(C3_QUEUE_WRAPPERS)
    target_sources(${app_ab_main} PRIVATE "${support}/wifi_get_ap_list_process.c"
                                          "${support}/wifi_clear_ap_list_process.c")
endif()
# An app that enables BT links the reconstructed controller too: keep the C replacements of
# IRAM-resident controller bodies in IRAM, as targets/esp32c3/baseline/main/CMakeLists.txt does for the BLE workload.
# With C3_ROM_OVERRIDE_BT (fixtures rom-override-02, ble-soak-01) the ROM-bound controller bodies'
# C goes to IRAM too, as targets/esp32c3/baseline/main/CMakeLists.txt selects for the BLE workload's removed-romov.
if(CONFIG_BT_ENABLED AND C3_RATE_HELPERS)
    if(C3_ROM_OVERRIDE AND C3_ROM_OVERRIDE_BT AND (NOT DEFINED C3_ROM_OVERRIDE_IRAM OR C3_ROM_OVERRIDE_IRAM))
        __ldgen_add_fragment_files("${support}/btdm_iram_rom_override.lf")
    else()
        __ldgen_add_fragment_files("${support}/btdm_iram.lf")
    endif()
endif()
if(C3_BULK_SCAN_API)
    target_sources(${app_ab_main} PRIVATE "${support}/esp_wifi_scan_get_ap_records.c")
endif()
