/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include "coexist/coexist.h"

static uint16_t *status_word(uint32_t type)
{
    switch (type) {
    case COEX_SCHM_ST_TYPE_WIFI:          return &coex_schm_env.wifi_status;
    case COEX_SCHM_ST_TYPE_BLE:           return &coex_schm_env.ble_status;
    case COEX_SCHM_ST_TYPE_BT:            return &coex_schm_env.bt_status;
    case COEX_SCHM_ST_TYPE_EXTERNAL_COEX: return &coex_schm_env.external_coex_status;
    case COEX_SCHM_ST_TYPE_I154:          return &coex_schm_env.i154_status;
    default:                              return NULL;
    }
}

void coex_schm_status_bit_clear(uint32_t type, uint32_t status)
{
    if (coex_schm_lock() != ESP_OK)
        return;

    uint16_t *word = status_word(type);
    if (word != NULL && (*word & status) != 0) {
        *word &= ~status;
        coex_schm_status_change();
    }

    coex_schm_unlock();
}
