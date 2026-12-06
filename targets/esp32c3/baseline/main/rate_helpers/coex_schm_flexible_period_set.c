/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include "coexist/coexist.h"

int coex_schm_flexible_period_set(uint8_t period)
{
    if (coex_schm_lock() != ESP_OK)
        return ESP_FAIL;

    coex_schm_env.flexible_period = period;
    coex_schm_unlock();
    return ESP_OK;
}
