/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void **r_plf_funcs_p;
extern uint32_t f_ll_phy_update_ind_handler(void *, uint32_t, uint32_t);

uint32_t ll_phy_update_ind_handler_hack(void *arg0, uint32_t arg1,
                                       uint32_t arg2)
{
    typedef const uint8_t *(*platform_fn_t)(void *, uint32_t, uint32_t);

    platform_fn_t platform_fn = (platform_fn_t)r_plf_funcs_p[60];
    const uint8_t *config = platform_fn(arg0, arg1, arg2);

    if (config[24] == 0)
        return 36u;

    return f_ll_phy_update_ind_handler(arg0, arg1, arg2);
}
