/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include "coexist/coexist.h"

uint32_t coex_schm_interval_get(void)
{
    if (coex_schm_lock() != ESP_OK)
        return 0;

    uint32_t interval = coex_schm_env.interval;
    coex_schm_unlock();
    return interval;
}
