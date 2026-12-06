# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: Apache-2.0
idf_component_register(SRCS "apsta_nat.c"
                       PRIV_REQUIRES app_common esp_http_server esp_timer esp_wifi esp_netif)
