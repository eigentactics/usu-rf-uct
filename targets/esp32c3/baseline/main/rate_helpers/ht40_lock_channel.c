/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint8_t ht40_channel[15];
extern uint8_t ht40_channel_filter[15];

uint32_t ht40_lock_channel(uint32_t channel, uint32_t filter)
{
    if ((uint8_t)(channel - 1u) > 13u)
        return 0;

    uint8_t count = ht40_channel[channel];

    if (count == 0) {
        ht40_channel[channel] = 1;
        ht40_channel_filter[channel] = (uint8_t)filter;
    } else if ((uint32_t)ht40_channel_filter[channel] == filter) {
        ht40_channel[channel] = (uint8_t)(count + 1u);
    } else {
        ht40_channel[channel] = (uint8_t)(count - 1u);
    }

    return ht40_channel[channel] >= 2u;
}
