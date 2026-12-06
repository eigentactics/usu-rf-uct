/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include "coexist/coexist.h"

int coex_wifi_channel_get(uint8_t *primary, uint8_t *secondary)
{
    if (primary == NULL || secondary == NULL) {
        coexist_printf("[%u] Invalid argument for %s\n", COEX_LOG_TIME(), __func__);
        return ESP_ERR_INVALID_ARG;
    }

    if (coex_schm_lock() != ESP_OK)
        return ESP_FAIL;

    *primary = coex_schm_env.wifi_channel_primary;
    *secondary = coex_schm_env.wifi_channel_secondary;
    coex_schm_unlock();
    return ESP_OK;
}
