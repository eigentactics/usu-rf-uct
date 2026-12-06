/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

static int32_t rv32_signed(uint32_t bits)
{
    if (bits <= (uint32_t)INT32_MAX)
        return (int32_t)bits;
    return -1 - (int32_t)(UINT32_MAX - bits);
}

uint32_t bt_chan_pwr_interp(uint32_t addr, uint32_t channel)
{
    const volatile int8_t *p = (const volatile int8_t *)(uintptr_t)addr;
    int32_t mid = p[1];
    int32_t base;
    uint32_t numerator;

    if (channel > 37u) {
        int32_t hi = p[2];
        base = mid;
        numerator = (uint32_t)(hi - mid) * (channel - 37u) + 12u;
    } else {
        base = p[0];
        numerator = (uint32_t)(mid - base) * (channel - 12u)
                  + (channel <= 12u ? (uint32_t)-12 : 12u);
    }

    int32_t result = base + rv32_signed(numerator) / 25;
    uint32_t low = (uint32_t)result & 0xffu;
    return (low ^ 0x80u) - 0x80u;
}
