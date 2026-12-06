/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include "coexist/coexist.h"

int coex_schm_interval_set(uint32_t interval)
{
    if (coex_schm_lock() != ESP_OK)
        return ESP_FAIL;

    coex_schm_env.interval = interval;
    coex_schm_unlock();
    return ESP_OK;
}
