# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: Apache-2.0
idf_component_register(SRCS "coex_station.c" "ble_load.c"
                       PRIV_REQUIRES bt esp_coex esp_phy esp_rom esp_wifi esp_netif esp_event esp_http_server esp_timer nvs_flash)
