/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void **r_modules_funcs_p;

uint32_t r_ke_sleep_check(void)
{
    typedef uint32_t (*check_fn)(void);
    check_fn check = (check_fn)r_modules_funcs_p[62];

    return check() == 0;
}
