/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void **g_osi_funcs_p;
extern long long __divdi3(long long, long long);

uint32_t sc_uptime_ms(void)
{
    typedef int64_t (*uptime_fn)(void);
    uptime_fn get_uptime_us = (uptime_fn)g_osi_funcs_p[264 / sizeof(void *)];
    int64_t uptime_us = get_uptime_us();

    return (uint32_t)__divdi3((long long)uptime_us, 1000LL);
}
