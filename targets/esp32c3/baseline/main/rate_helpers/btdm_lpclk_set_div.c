/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

uint32_t btdm_lpclk_set_div(uint32_t div)
{
    const uint32_t mask = UINT32_C(0x0fff);
    if ((div & ~mask) != 0)
        return 0;

    volatile uint32_t *const reg =
        (volatile uint32_t *)(uintptr_t)UINT32_C(0x600c0020);

    uint32_t old = *reg;
    *reg = (old & ~mask) | div;

    uint32_t readback = *reg;
    return (readback & mask) == div;
}
