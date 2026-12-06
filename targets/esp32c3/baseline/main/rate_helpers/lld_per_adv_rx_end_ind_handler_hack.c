/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void **r_plf_funcs_p;

extern uint32_t f_lld_per_adv_rx_end_ind_handler_hack(
    uint32_t, uint32_t, uint32_t, uint32_t);

uint32_t lld_per_adv_rx_end_ind_handler_hack(
    uint32_t a0, uint32_t a1, uint32_t a2, uint32_t a3)
{
    typedef const uint8_t *(*platform_fn_t)(
        uint32_t, uint32_t, uint32_t, uint32_t);

    platform_fn_t platform_fn = (platform_fn_t)r_plf_funcs_p[240 / 4];
    const uint8_t *state = platform_fn(a0, a1, a2, a3);

    if (state[24] == 0)
        return 0;

    return f_lld_per_adv_rx_end_ind_handler_hack(a0, a1, a2, a3);
}
