/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint8_t fixed_chan_idx[];
extern uint8_t aux_chan_idx[];
extern uint32_t r_lld_ch_idx_get(void);

uint32_t r_lld_ch_idx_get_hack(void)
{
    if (fixed_chan_idx[0] != 0)
        return aux_chan_idx[0];

    return r_lld_ch_idx_get();
}
