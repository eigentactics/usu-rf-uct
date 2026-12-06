/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint8_t ble_2_rf_chan_tab[40];
extern void **r_plf_funcs_p;

uint32_t r_lld_cca_sw_chan_check(uint32_t channel)
{
    typedef uint32_t (*chan_check_fn)(uint32_t, uint32_t, uint32_t);
    chan_check_fn check = (chan_check_fn)r_plf_funcs_p[57];

    return check(1u, 15u, ble_2_rf_chan_tab[channel]);
}
