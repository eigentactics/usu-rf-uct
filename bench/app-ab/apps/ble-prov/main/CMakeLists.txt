# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: Apache-2.0
idf_component_register(SRCS "ble_prov.c"
                       PRIV_REQUIRES esp_timer esp_wifi nvs_flash)
