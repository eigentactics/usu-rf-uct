/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include "coexist/coexist.h"

int coex_wifi_channel_set(uint8_t primary, uint8_t secondary)
{
    if (coex_schm_lock() != ESP_OK)
        return ESP_FAIL;

    void (*changed)(uint8_t, uint8_t) = coex_schm_env.wifi_channel_change_cb;
    coex_schm_env.wifi_channel_primary = primary;
    coex_schm_env.wifi_channel_secondary = secondary;
    coex_schm_unlock();

    if (changed != NULL)
        changed(primary, secondary);

    return ESP_OK;
}
