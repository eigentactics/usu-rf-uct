/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

uint32_t rom2_temp_to_power1(uint32_t a, uint32_t b, uint32_t mode)
{
    int32_t delta = (int32_t)((a - b) & UINT32_C(0xffff));
    if (delta >= 32768)
        delta -= 65536;

    int32_t divisor;
    if (mode != 0)
        divisor = delta > 0 ? 4 : 5;
    else
        divisor = delta > 0 ? 6 : 4;

    uint32_t low = (uint32_t)(delta / divisor) & UINT32_C(0xff);
    return (low ^ UINT32_C(0x80)) - UINT32_C(0x80);
}
