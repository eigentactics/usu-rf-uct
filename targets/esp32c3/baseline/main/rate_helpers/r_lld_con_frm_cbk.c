/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void **r_ip_funcs_p;
extern void **r_plf_funcs_p;

typedef uint32_t (*frame_handler_t)(uint32_t, uint32_t);
typedef uint32_t (*frame_end_handler_t)(uint32_t, uint32_t, uint32_t);
typedef uint32_t (*fallback_handler_t)(uint32_t, uint32_t,
                                       const char *, uint32_t);

uint32_t r_lld_con_frm_cbk(uint32_t arg0, uint32_t arg1, uint32_t event)
{
    uint32_t link_id = arg1 & UINT32_C(0xff);

    switch (event) {
    case 0:
    case 1:
        return ((frame_end_handler_t)r_ip_funcs_p[860 / 4])
            (link_id, arg0, event);
    case 2:
        return ((frame_handler_t)r_ip_funcs_p[932 / 4])(link_id, arg0);
    case 3:
        return ((frame_handler_t)r_ip_funcs_p[960 / 4])(link_id, arg0);
    case 4:
        return ((frame_handler_t)r_ip_funcs_p[864 / 4])(link_id, event);
    default:
        return ((fallback_handler_t)r_plf_funcs_p[12 / 4])
            (arg1, event, "lld_con.c", UINT32_C(0xe90));
    }
}
