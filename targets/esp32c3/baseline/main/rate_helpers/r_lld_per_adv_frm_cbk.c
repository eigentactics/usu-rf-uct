/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void **r_ip_funcs_p;
extern void **r_plf_funcs_p;

typedef uint32_t (*ip_callback_t)(uint32_t, uint32_t, uint32_t);
typedef uint32_t (*platform_callback_t)(uint32_t, uint32_t,
                                        const char *, uint32_t);

uint32_t r_lld_per_adv_frm_cbk(uint32_t arg0, uint32_t arg1, uint32_t mode)
{
    switch (mode) {
    case 0:
    case 1:
        return ((ip_callback_t)r_ip_funcs_p[188])((uint8_t)arg1, arg0, mode);
    case 2:
        return arg1;
    case 4:
        return ((ip_callback_t)r_ip_funcs_p[189])((uint8_t)arg1, mode, mode);
    default:
        return ((platform_callback_t)r_plf_funcs_p[3])(
            arg1, mode, "lld_per_adv.c", 1199u);
    }
}
