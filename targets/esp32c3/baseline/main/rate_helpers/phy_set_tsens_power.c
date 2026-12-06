/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include "phy/regs.h"

__attribute__((weak))
uint32_t phy_set_tsens_power(uint32_t power)
{
    volatile uint32_t *const reg = (volatile uint32_t *)(uintptr_t)APB_SARADC_APB_TSENS_CTRL_REG;
    const uint32_t mask = APB_SARADC_TSENS_PU;
    uint32_t value = *reg;

    value = (value & ~mask) | ((power & 1u) << APB_SARADC_TSENS_PU_S);
    *reg = value;
    return value;
}
