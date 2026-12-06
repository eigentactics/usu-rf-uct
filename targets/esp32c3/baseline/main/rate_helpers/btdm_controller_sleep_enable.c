/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void **r_plf_funcs_p;

uint32_t btdm_controller_sleep_enable(void)
{
    typedef uint32_t (*sleep_enable_fn)(void);
    return ((sleep_enable_fn)r_plf_funcs_p[13])();
}
