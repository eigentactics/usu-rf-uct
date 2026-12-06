# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: Apache-2.0
# http-station with linker --wrap counters on the station's beacon/TIM power-save path, for the
# app-ab-02 reconnect finding. Ours image only: in retail these calls are internal to pm.o.
# pmdiag.c prints one "APP pmdiag" line per second.
set(C3_PMDIAG_SYMBOLS pm_rx_beacon_process pm_process_tim pm_is_in_wifi_slice_threshold pm_go_to_wake
    esp_wifi_start)
get_filename_component(C3_PMDIAG_DIR "${CMAKE_CURRENT_LIST_DIR}" REALPATH)
idf_component_register(SRCS "http_station.c" "pmdiag.c"
                       INCLUDE_DIRS "${C3_PMDIAG_DIR}/../../../../../targets/esp32c3/baseline/main/rate_helpers"
                       PRIV_REQUIRES esp_wifi esp_netif esp_event esp_http_server esp_timer nvs_flash)
foreach(symbol IN LISTS C3_PMDIAG_SYMBOLS)
    target_link_libraries(${COMPONENT_LIB} INTERFACE "-Wl,--wrap=${symbol}")
endforeach()
