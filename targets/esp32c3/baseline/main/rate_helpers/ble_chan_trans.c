/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

uint32_t ble_chan_trans(uint32_t channel)
{
    if (channel == 0u)
        return 37u;
    if (channel == 12u)
        return 38u;
    if (channel == 39u)
        return 39u;
    if (channel <= 11u)
        return channel - 1u;
    if (channel <= 38u)
        return channel - 2u;
    return 0u;
}
