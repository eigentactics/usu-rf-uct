/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void **r_ip_funcs_p;

uint32_t r_sch_plan_chk(uint32_t arg)
{
    typedef uint32_t (*check_fn)(uint32_t, uint32_t, uint32_t, uint32_t);
    check_fn check = (check_fn)r_ip_funcs_p[443];

    return check(1u, 0u, 0u, arg);
}
