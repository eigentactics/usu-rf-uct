/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include "phy/regs.h"

uint32_t txiq_set_reg(uint32_t value, uint32_t selector)
{
    volatile uint32_t *const reg =
        (volatile uint32_t *)(uintptr_t)(DR_REG_FE_BASE + 0x7cu);
    const int32_t limit = selector == 0u ? 31 : 15;
    int32_t coefficient = (int32_t)value;

    if (coefficient > limit)
        coefficient = limit;
    else if (coefficient < -limit)
        coefficient = -limit;

    const uint32_t result = (uint32_t)coefficient;
    const uint32_t shift = selector == 0u ? 5u : 0u;
    const uint32_t mask = (selector == 0u ? 63u : 31u) << shift;
    const uint32_t old = *reg;

    *reg = (old & ~mask) | ((result << shift) & mask);
    return result;
}
