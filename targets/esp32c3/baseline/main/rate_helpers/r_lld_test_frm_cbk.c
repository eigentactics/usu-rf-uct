/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void **r_ip_funcs_p;
extern void **r_plf_funcs_p;

typedef uint32_t (*ip_callback_t)(uint32_t, uint32_t, uint32_t);
typedef uint32_t (*plf_callback_t)(uint32_t, uint32_t, const char *, uint32_t);

uint32_t r_lld_test_frm_cbk(uint32_t arg0, uint32_t arg1, uint32_t event)
{
    switch (event) {
    case 0:
    case 1:
        return ((ip_callback_t)r_ip_funcs_p[520 / 4])(arg0, event, event);
    case 2:
        return ((ip_callback_t)r_ip_funcs_p[528 / 4])(arg0, event, event);
    default:
        return ((plf_callback_t)r_plf_funcs_p[12 / 4])(
            arg1, event, "lld_test.c", 581);
    }
}
