/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void **r_plf_funcs_p;

uint32_t r_emi_init(void)
{
    typedef void (*init_fn)(void);
    typedef uint32_t (*result_fn)(void);

    ((init_fn)r_plf_funcs_p[42])();
    return ((result_fn)r_plf_funcs_p[43])();
}
