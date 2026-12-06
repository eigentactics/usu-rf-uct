/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

uint32_t DurAddrGet(uint32_t value)
{
    static const uint32_t addresses[] = {
        0x600342ccu,
        0x60034280u,
        0x60034234u,
        0x600341e8u,
        0x6003419cu,
        0x60034150u,
        0x60034104u
    };
    uint32_t index = value - 11u;

    return index <= 6u ? addresses[index] : 0x60034318u;
}
