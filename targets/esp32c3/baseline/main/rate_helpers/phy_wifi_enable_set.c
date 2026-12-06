/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include "phy/regs.h"

__attribute__((section(".iram1")))
uint32_t phy_wifi_enable_set(uint32_t enable)
{
    volatile uint32_t *const reg =
        (volatile uint32_t *)(uintptr_t)SYSCON_WIFI_BB_CFG_REG;
    uint32_t value = *reg;

    if (enable != 0u)
        value |= 2u;
    else
        value &= ~2u;

    *reg = value;
    return enable;
}
