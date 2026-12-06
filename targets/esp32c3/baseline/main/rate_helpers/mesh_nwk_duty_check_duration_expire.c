/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void **g_osi_funcs_p;

uint32_t mesh_nwk_duty_check_duration_expire(uint32_t duration_minutes,
                                             uint32_t start_low,
                                             uint32_t start_high)
{
    if (duration_minutes & UINT32_C(0x80000000))
        return 0;

    typedef uint64_t (*time_fn_t)(void);
    time_fn_t get_time = (time_fn_t)g_osi_funcs_p[264 / 4];
    uint64_t now = get_time();
    uint64_t start = ((uint64_t)start_high << 32) | start_low;
    uint64_t elapsed = now - start;
    uint64_t duration = (uint64_t)duration_minutes * UINT64_C(60000000);

    return elapsed <= INT64_MAX && elapsed >= duration;
}
