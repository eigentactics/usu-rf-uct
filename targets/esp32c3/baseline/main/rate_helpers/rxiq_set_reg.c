/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include "phy/regs.h"

uint32_t rxiq_set_reg(uint32_t value, uint32_t mode)
{
    volatile uint32_t *const reg =
        (volatile uint32_t *)(uintptr_t)(DR_REG_FE_BASE + 0x7cu);
    int32_t setting = (int32_t)(value & UINT32_C(0x7fffffff));

    if (value & UINT32_C(0x80000000))
        setting += INT32_MIN;

    if (mode != 0) {
        if (setting > 31)
            setting = 15;
        else
            setting /= 2;
        if (setting < -15)
            setting = -15;

        uint32_t old = *reg;
        *reg = (old & UINT32_C(0xffe0ffff)) |
               (((uint32_t)setting & UINT32_C(0x1f)) << 16);
        return (uint32_t)(setting * 2);
    }

    if (setting > 31)
        setting = 31;
    else if (setting < -31)
        setting = -31;

    uint32_t old = *reg;
    *reg = (old & UINT32_C(0xf81fffff)) |
           (((uint32_t)setting & UINT32_C(0x3f)) << 21);
    return (uint32_t)setting;
}
