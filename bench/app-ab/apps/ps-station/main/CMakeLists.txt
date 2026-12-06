# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: Apache-2.0
idf_component_register(SRCS "ps_station.c"
                       PRIV_REQUIRES esp_wifi esp_netif esp_event esp_http_server esp_timer esp_pm nvs_flash
                                     power_trace)
