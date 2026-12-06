/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include "phy/regs.h"

uint32_t phy_close_pa(uint32_t close)
{
    volatile uint32_t *const reg_10c = (volatile uint32_t *)(uintptr_t)(DR_REG_FE_BASE + 0x10cu);
    volatile uint32_t *const reg_110 = (volatile uint32_t *)(uintptr_t)(DR_REG_FE_BASE + 0x110u);

    if (close != 0u) {
        *reg_110 = (*reg_110 & 0xfffff3ffu) | 0x800u;
        *reg_10c &= ~0x4u;
        *reg_10c &= ~0x10u;
    } else {
        *reg_10c |= 0x4u;
        *reg_10c |= 0x10u;
        *reg_110 &= 0xfffff3ffu;
    }

    return close;
}
