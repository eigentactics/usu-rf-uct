/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include "coexist/coexist.h"

/* esp_coex_status_type_t (esp_coexist.h) plus the internal 802.15.4 type. */
int esp_coex_status_bit_clear(uint32_t type, uint32_t status)
{
    switch (type) {
    case COEX_SCHM_ST_TYPE_WIFI:
        coexist_printf("[%u] Do not support set coexistence WiFi status\n", COEX_LOG_TIME());
        return ESP_ERR_INVALID_ARG;
    case COEX_SCHM_ST_TYPE_BLE:
        if (status != ESP_COEX_BLE_ST_MESH_CONFIG && status != ESP_COEX_BLE_ST_MESH_TRAFFIC &&
            status != ESP_COEX_BLE_ST_MESH_STANDBY) {
            coexist_printf("[%u] Incorrect coexistence BLE status: %d\n", COEX_LOG_TIME(), status);
            return ESP_ERR_INVALID_ARG;
        }
        break;
    case COEX_SCHM_ST_TYPE_BT:
        if (status != ESP_COEX_BT_ST_A2DP_STREAMING && status != ESP_COEX_BT_ST_A2DP_PAUSED) {
            coexist_printf("[%u] Incorrect coexistence BT status: %d\n", COEX_LOG_TIME(), status);
            return ESP_ERR_INVALID_ARG;
        }
        break;
    case COEX_SCHM_ST_TYPE_I154:
        if (status != COEX_I154_ST_BIT) {
            coexist_printf("[%u] Incorrect coexistence 802.15.4 status: %d\n", COEX_LOG_TIME(), status);
            return ESP_ERR_INVALID_ARG;
        }
        break;
    default:
        break;
    }

    coex_schm_status_bit_clear(type, status);
    return ESP_OK;
}
