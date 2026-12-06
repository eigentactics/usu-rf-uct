/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

uint32_t rw_le_v9_set_dbaddr(uint32_t high, uint32_t low, uint32_t control)
{
    volatile uint32_t *const low_reg = (volatile uint32_t *)(uintptr_t)0x60031024u;
    volatile uint32_t *const high_reg = (volatile uint32_t *)(uintptr_t)0x60031028u;
    const uint32_t high16 = high & 0xffffu;

    *low_reg = low;

    uint32_t value = *high_reg;
    *high_reg = (value & 0xffff0000u) | high16;

    value = *high_reg;
    *high_reg = (value & 0xfffeffffu) | ((control & 1u) << 16);

    return high16;
}
