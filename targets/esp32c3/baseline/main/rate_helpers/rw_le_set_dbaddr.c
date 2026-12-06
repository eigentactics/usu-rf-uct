/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

uint32_t rw_le_set_dbaddr(uint32_t low, uint32_t value)
{
    *(volatile uint32_t *)(uintptr_t)0x60031224u = value;

    volatile uint32_t *const reg =
        (volatile uint32_t *)(uintptr_t)0x60031228u;
    uint32_t previous = *reg;
    low &= 0x0000ffffu;
    *reg = (previous & 0xffff0000u) | low;

    return low;
}
