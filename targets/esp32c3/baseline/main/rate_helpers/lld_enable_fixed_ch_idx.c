/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint8_t fixed_chan_idx[];

uint32_t lld_enable_fixed_ch_idx(uint32_t idx)
{
    fixed_chan_idx[0] = (uint8_t)idx;
    return 0;
}
