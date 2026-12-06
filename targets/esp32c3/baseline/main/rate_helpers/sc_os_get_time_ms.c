/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint32_t sc_v2_fixed_delta;
extern uint32_t sc_uptime_ms(void);

uint32_t sc_os_get_time_ms(void)
{
    if (sc_v2_fixed_delta == 0) {
        sc_v2_fixed_delta = sc_uptime_ms() + UINT32_C(65536);
    }

    uint32_t now = sc_uptime_ms();
    return now - sc_v2_fixed_delta;
}
