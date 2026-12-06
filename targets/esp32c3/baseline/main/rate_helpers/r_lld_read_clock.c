/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void **r_modules_funcs_p;

uint32_t r_lld_read_clock(void)
{
    typedef uint32_t (*read_clock_fn)(void);
    read_clock_fn read_clock = (read_clock_fn)r_modules_funcs_p[177];
    return read_clock();
}
