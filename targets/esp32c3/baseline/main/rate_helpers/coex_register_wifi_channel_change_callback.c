/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include "coexist/coexist.h"

int coex_register_wifi_channel_change_callback(void (*callback)(uint8_t primary, uint8_t secondary))
{
    if (coex_schm_lock() != ESP_OK)
        return ESP_FAIL;

    coex_schm_env.wifi_channel_change_cb = callback;
    coex_schm_unlock();
    return ESP_OK;
}
