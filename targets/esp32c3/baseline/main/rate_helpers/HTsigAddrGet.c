/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

uint32_t HTsigAddrGet(uint32_t selector)
{
    static const uint32_t addresses[27] = {
        0x60034054u, 0x60034008u, 0x60033fbcu,
        0x60034300u, 0x60034300u, 0x60034300u,
        0x60034300u, 0x60034300u, 0x60034300u, 0x60034300u,
        0x600342b4u, 0x60034268u, 0x6003421cu, 0x600341d0u,
        0x60034184u, 0x60034138u, 0x600340ecu,
        0x60034300u, 0x60034300u, 0x60034300u,
        0x600342b4u, 0x60034268u, 0x6003421cu, 0x600341d0u,
        0x60034184u, 0x60034138u, 0x600340ecu
    };

    uint32_t index = selector - 1u;
    return index < 27u ? addresses[index] : 0x60034300u;
}
