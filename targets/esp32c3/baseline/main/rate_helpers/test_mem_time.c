/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern int phy_printf(const char *, ...);

uint32_t test_mem_time(uint32_t read_mode, uint32_t unused)
{
    volatile uint32_t *const timer =
        (volatile uint32_t *)(uintptr_t)0x60035000u;
    volatile uint32_t *const reg =
        (volatile uint32_t *)(uintptr_t)0x600061fcu;
    const uint32_t start = *timer;

    (void)unused;

    if (read_mode != 0u) {
        uint32_t last;
        for (unsigned remaining = 100u; remaining != 0u; --remaining)
            last = *reg;

        const uint32_t end = *timer;
        return (uint32_t)phy_printf("time=%dus\n", (int32_t)(end - start),
                                    last);
    }

    for (unsigned remaining = 100u; remaining != 0u; --remaining)
        *reg = 0u;

    const uint32_t end = *timer;
    return (uint32_t)phy_printf("time=%dus\n", (int32_t)(end - start));
}
