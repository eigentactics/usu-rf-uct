/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include "coexist/coexist.h"

int coex_schm_register_callback(uint32_t type, void *callback)
{
    if (coex_schm_lock() != ESP_OK)
        return ESP_FAIL;

    int result = ESP_OK;
    switch (type) {
    case COEX_SCHM_CALLBACK_TYPE_WIFI:
        coex_schm_env.wifi_cb = (coex_schm_phase_cb_t)callback;
        break;
    case COEX_SCHM_CALLBACK_TYPE_BT:
        coex_schm_env.bt_cb = (coex_schm_phase_cb_t)callback;
        break;
    default:
        result = ESP_FAIL;
        break;
    }

    coex_schm_unlock();
    return result;
}
