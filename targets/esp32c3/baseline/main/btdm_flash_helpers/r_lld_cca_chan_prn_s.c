/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint16_t r_lld_cca_chan_perm(uint16_t value);

uint16_t r_lld_cca_chan_prn_s(uint16_t counter, uint16_t channel_id)
{
    uint16_t value = (uint16_t)(counter ^ channel_id);

    for (unsigned int i = 0; i < 3; ++i) {
        value = r_lld_cca_chan_perm(value);
        value = (uint16_t)(17u * value + channel_id);
    }

    return value;
}
