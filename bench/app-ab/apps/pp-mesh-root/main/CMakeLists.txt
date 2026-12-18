# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: Apache-2.0
idf_component_register(SRCS "pp_mesh_root.c"
                       PRIV_REQUIRES esp_wifi esp_netif esp_event nvs_flash)
