/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include "coexist/coexist.h"

uint8_t coex_schm_curr_period_get(void)
{
    if (coex_schm_lock() != ESP_OK)
        return 1;

    uint8_t period = 1;
    if (coex_schm_env.scheme != NULL)
        period = coex_schm_env.scheme->period;

    coex_schm_unlock();
    return period;
}
