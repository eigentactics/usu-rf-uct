/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include "phy/regs.h"

uint32_t phy_set_cca_cnt(uint32_t count, uint32_t enable)
{
    volatile uint32_t *const reg = (volatile uint32_t *)(uintptr_t)(DR_REG_BB_BASE + 0x58u);
    uint32_t value = *reg;

    count &= 0x07ffffffu;
    *reg = (value & 0xf8000000u) | count;

    if (enable != 0u) {
        value = *reg;
        *reg = value | 0x18000000u;
    }

    return count;
}
