# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: Apache-2.0
idf_component_register(SRCS "ota_client.c"
                       PRIV_REQUIRES app_common esp_https_ota esp_http_client app_update esp_partition
                                     esp_app_format nvs_flash esp_timer esp_wifi)
