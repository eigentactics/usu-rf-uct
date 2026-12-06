/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void **r_modules_funcs_p;
extern void **r_plf_funcs_p;

uint32_t r_bt_rtp_get_txpwr_idx_by_act_hack(uint32_t activity,
                                          uint32_t selector)
{
    typedef uint32_t (*lookup_fn)(uint32_t, uint8_t *);
    typedef const uint8_t *(*fallback_fn)(uint32_t);

    uint8_t index = 0;

    if (((lookup_fn)r_modules_funcs_p[516 / 4])(selector, &index) == 0 &&
        ((lookup_fn)r_modules_funcs_p[504 / 4])(activity, &index) == 0) {
        const uint8_t *entry = ((fallback_fn)r_plf_funcs_p[244 / 4])(0);
        index = entry[1];
    }

    return index;
}
