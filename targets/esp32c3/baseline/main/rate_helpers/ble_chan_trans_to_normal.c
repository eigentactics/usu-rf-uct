/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

uint32_t ble_chan_trans_to_normal(uint32_t channel)
{
    if (channel <= 10u)
        return channel + 1u;
    if (channel <= 36u)
        return channel + 2u;
    if (channel == 38u)
        return 12u;
    if (channel == 39u)
        return channel;
    return 0u;
}
