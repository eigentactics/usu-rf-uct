/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint8_t fixed_chan_idx[];

uint32_t lld_fixed_ch_idx_state_check(void)
{
    return fixed_chan_idx[0];
}
