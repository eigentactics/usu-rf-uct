/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void **r_plf_funcs_p;
extern void **r_ip_funcs_p;

extern uint32_t f_llc_op_phy_upd_ind_handler(void *, void *, uint32_t,
                                           uint32_t);

typedef const unsigned char *(*platform_lookup_fn)(void *, void *, uint32_t,
                                                   uint32_t);
typedef void (*ip_notify_fn)(uint32_t, uint32_t, uint32_t, uint32_t);

uint32_t llc_op_phy_upd_ind_handler(void *arg0, void *arg1, uint32_t arg2,
                                   uint32_t arg3)
{
    const unsigned char *config =
        ((platform_lookup_fn)r_plf_funcs_p[240 / 4])(arg0, arg1, arg2, arg3);

    if (config[24] != 0)
        return f_llc_op_phy_upd_ind_handler(arg0, arg1, arg2, arg3);

    if (((const unsigned char *)arg1)[14] != 0)
        ((ip_notify_fn)r_ip_funcs_p[1604 / 4])(arg2 >> 8, 12, 0, 0);

    return 0;
}
