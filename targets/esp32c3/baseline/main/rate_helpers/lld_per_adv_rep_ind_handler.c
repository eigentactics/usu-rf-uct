/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void **r_plf_funcs_p;
extern uint32_t f_lld_per_adv_rep_ind_handler(uint32_t, uint32_t,
                                             uint32_t, uint32_t);

uint32_t lld_per_adv_rep_ind_handler(uint32_t a0, uint32_t a1,
                                   uint32_t a2, uint32_t a3)
{
    typedef const uint8_t *(*platform_fn)(uint32_t, uint32_t,
                                         uint32_t, uint32_t);

    platform_fn get_config = (platform_fn)r_plf_funcs_p[240u / 4u];
    const uint8_t *config = get_config(a0, a1, a2, a3);

    if (config[24] == 0)
        return 0;

    return f_lld_per_adv_rep_ind_handler(a0, a1, a2, a3);
}
