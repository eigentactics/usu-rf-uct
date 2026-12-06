/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint8_t aux_chan_idx[];

uint32_t lld_ch_idx_set(uint32_t channel)
{
    if (channel > 36u)
        return 1u;

    aux_chan_idx[0] = (uint8_t)channel;
    return 0u;
}
