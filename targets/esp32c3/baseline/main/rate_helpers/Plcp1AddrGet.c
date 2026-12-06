/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

uint32_t Plcp1AddrGet(uint32_t value)
{
    static const uint32_t addresses[27] = {
        0x6003404c, 0x60034000, 0x60033fb4,
        0x600342f8, 0x600342f8, 0x600342f8, 0x600342f8,
        0x600342f8, 0x600342f8, 0x600342f8,
        0x600342ac, 0x60034260, 0x60034214, 0x600341c8,
        0x6003417c, 0x60034130, 0x600340e4,
        0x600342f8, 0x600342f8, 0x600342f8,
        0x600342ac, 0x60034260, 0x60034214, 0x600341c8,
        0x6003417c, 0x60034130, 0x600340e4
    };
    uint32_t index = value - 1u;

    return index < 27u ? addresses[index] : UINT32_C(0x600342f8);
}
