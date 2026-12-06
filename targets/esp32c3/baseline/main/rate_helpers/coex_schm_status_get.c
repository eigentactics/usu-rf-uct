/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include "coexist/coexist.h"

uint32_t coex_schm_status_get(uint32_t type)
{
    if (coex_schm_lock() != ESP_OK)
        return 0;

    uint32_t status = 0;
    switch (type) {
    case COEX_SCHM_ST_TYPE_WIFI:
        status = coex_schm_env.wifi_status;
        break;
    case COEX_SCHM_ST_TYPE_BLE:
        status = coex_schm_env.ble_status;
        break;
    case COEX_SCHM_ST_TYPE_BT:
        status = coex_schm_env.bt_status;
        break;
    default:
        break;
    }

    coex_schm_unlock();
    return status;
}
