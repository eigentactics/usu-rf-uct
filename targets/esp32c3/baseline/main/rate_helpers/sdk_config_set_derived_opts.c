/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void **r_plf_funcs_p;
extern uint32_t ble_txpwr_set_inter(uint32_t, uint32_t, uint32_t);

typedef const uint8_t *(*platform_config_fn)(void);

uint32_t sdk_config_set_derived_opts(void)
{
    const uint8_t *first = ((platform_config_fn)r_plf_funcs_p[14])();
    platform_config_fn get_config = (platform_config_fn)r_plf_funcs_p[14];
    uint32_t arg1 = first[13];
    const uint8_t *second = get_config();
    uint32_t arg2 = second[30];

    return ble_txpwr_set_inter(0, arg1, arg2);
}
