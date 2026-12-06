/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include "phy/regs.h"

uint32_t rom_phy_xpd_tsens(void);

/* The original leaves a0 unchanged. Model its incoming value as an
   argument to the implementation while retaining the public symbol. */
uint32_t rom_phy_xpd_tsens_impl(uint32_t incoming_a0)
    __asm__("rom_phy_xpd_tsens");

uint32_t rom_phy_xpd_tsens_impl(uint32_t incoming_a0)
{
    volatile uint32_t *const reg =
        (volatile uint32_t *)(uintptr_t)APB_SARADC_APB_TSENS_CTRL_REG;
    uint32_t value = *reg;
    *reg = value & ~APB_SARADC_TSENS_PU;
    return incoming_a0;
}
