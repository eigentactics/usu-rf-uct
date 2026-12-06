/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint32_t sampledeal(uint32_t);
extern int phy_printf(const char *, ...);

uint32_t accumiq(uint32_t base, uint32_t byte_count)
{
    uint32_t sum_high = 0;
    uint32_t sum_low = 0;
    uint32_t sum_squares = 0;
    const uint32_t count = byte_count >> 2;

    for (uint32_t n = 0; n < count; ++n) {
        const uint32_t address = base + (n << 2);
        const uint32_t word = *(const volatile uint32_t *)(uintptr_t)address;
        const uint32_t low = sampledeal(word & 0x3ffu);
        const uint32_t high = sampledeal((word >> 10) & 0x3ffu);

        sum_high += high;
        sum_low += low;
        sum_squares += high * high + low * low;
    }

    return (uint32_t)phy_printf("%d %d %d\n",
                                (int)(int32_t)sum_high,
                                (int)(int32_t)sum_low,
                                (int)(int32_t)sum_squares);
}
