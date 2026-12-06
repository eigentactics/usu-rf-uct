/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void **r_ip_funcs_p;
extern void **r_plf_funcs_p;

typedef uint32_t (*frame_handler_t)(uint32_t, uint32_t, uint32_t);
typedef uint32_t (*platform_handler_t)(uint32_t, uint32_t,
                                       const char *, uint32_t);

uint32_t r_lld_adv_frm_cbk(uint32_t timestamp, uint32_t activity,
                          uint32_t type)
{
    switch (type) {
    case 0:
    case 1:
        return ((frame_handler_t)r_ip_funcs_p[110])(
            (uint8_t)activity, timestamp, type);
    case 2:
        return activity;
    case 4:
        return ((frame_handler_t)r_ip_funcs_p[111])(
            (uint8_t)activity, timestamp, type);
    default:
        return ((platform_handler_t)r_plf_funcs_p[3])(
            activity, type, "lld_adv.c", 3079u);
    }
}
