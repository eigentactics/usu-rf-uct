# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: Apache-2.0
idf_component_register(SRCS "smartconfig_station.c"
                       PRIV_REQUIRES esp_wifi esp_netif esp_event nvs_flash)
# Radio guard (snowball 06 ruling): every image of this app, retail or ours, routes the
# smartconfig library's channel switches and scan through main/smartconfig_station.c.
target_link_libraries(${COMPONENT_LIB} INTERFACE "-Wl,--wrap=esp_wifi_set_channel"
                      "-Wl,--wrap=esp_wifi_promiscuous_scan_start")
if(CONFIG_APP_SC_RXDIAG)
    target_link_libraries(${COMPONENT_LIB} INTERFACE "-Wl,--wrap=esp_wifi_set_promiscuous_rx_cb")
endif()
