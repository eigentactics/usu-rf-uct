/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void **r_plf_funcs_p;
extern uint32_t f_lld_phy_upd_cfm_handler(void *, uint32_t, uint32_t,
                                        uint32_t);

typedef const uint8_t *(*platform_config_fn)(void *, uint32_t, uint32_t,
                                            uint32_t);
typedef void (*platform_assert_fn)(const char *, const char *, uint32_t);

uint32_t lld_phy_upd_cfm_handler(void *param, uint32_t arg1, uint32_t arg2,
                                uint32_t arg3)
{
    platform_config_fn get_config = (platform_config_fn)r_plf_funcs_p[60];
    const uint8_t *config = get_config(param, arg1, arg2, arg3);

    if (config[24] != 0)
        return f_lld_phy_upd_cfm_handler(param, arg1, arg2, arg3);

    platform_assert_fn report_assert = (platform_assert_fn)r_plf_funcs_p[2];
    report_assert(0, "llc_phy_upd.c", 1573);
    return 0;
}
