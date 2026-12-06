/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void **r_modules_funcs_p;
extern void **r_ip_funcs_p;

uint32_t r_lld_hw_cca_evt_handler(void)
{
    typedef uint32_t (*handler_fn)(uint32_t);

    uint32_t result = ((handler_fn)r_modules_funcs_p[59])(14u);
    return ((handler_fn)r_ip_funcs_p[298])(result);
}
