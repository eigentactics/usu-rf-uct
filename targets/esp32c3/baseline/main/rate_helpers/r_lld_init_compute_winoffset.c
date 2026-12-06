/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void **r_plf_funcs_p;

uint32_t r_lld_init_compute_winoffset(uint32_t interval, uint32_t offset,
                                     uint32_t delay, uint32_t timestamp)
{
    uint32_t period = interval << 2;

    if (interval == 0) {
        typedef void (*assert_fn)(int, const char *, int);
        ((assert_fn)r_plf_funcs_p[2])(0, "lld_init.c", 148);
    }

    /* On RV32, REMU returns the dividend when the divisor is zero. */
    uint32_t remainder = period == 0 ? timestamp : timestamp % period;
    uint32_t window = (offset << 1) + period - remainder;
    uint32_t minimum = (delay << 2) + 8u;

    if (window < minimum)
        window += period;

    return ((window >> 2) - delay) & UINT32_C(0xffff);
}
