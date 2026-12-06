/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include "phy/regs.h"

__attribute__((section(".iram1")))
uint32_t rom_phy_bbpll_cal(uint32_t enable)
{
    volatile uint32_t *const reg = (volatile uint32_t *)(uintptr_t)I2C_MST_ANA_CONF0_REG;
    uint32_t value = *reg;

    value = (value & ~UINT32_C(0x0c)) |
            (enable != 0 ? UINT32_C(0x08) : UINT32_C(0x04));
    *reg = value;

    return enable;
}
