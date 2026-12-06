/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint8_t coex_schm_env[64];
extern int coex_schm_lock(void);
extern int coex_schm_unlock(void);

uint32_t coex_schm_curr_period_get(void)
{
    uint32_t period = 1;

    if (coex_schm_lock() == 0) {
        const volatile uint8_t *scheme =
            *(uint8_t *const volatile *)(const void *)coex_schm_env;

        if (scheme != 0) {
            period = scheme[1];
        }

        coex_schm_unlock();
    }

    return period;
}
