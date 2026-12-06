# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: Apache-2.0
idf_component_register(SRCS "https_client.c"
                       PRIV_REQUIRES app_common esp_http_client esp-tls esp_timer esp_wifi)
