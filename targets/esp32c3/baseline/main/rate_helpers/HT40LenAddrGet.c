/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

uint32_t HT40LenAddrGet(uint32_t value)
{
    static const uint32_t addresses[] = {
        UINT32_C(0x600342c4),
        UINT32_C(0x60034278),
        UINT32_C(0x6003422c),
        UINT32_C(0x600341e0),
        UINT32_C(0x60034194),
        UINT32_C(0x60034148),
        UINT32_C(0x600340fc)
    };

    uint32_t index = value - UINT32_C(11);
    if (index > UINT32_C(6))
        return UINT32_C(0x60034310);

    return addresses[index];
}
