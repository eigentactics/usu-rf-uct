/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include "phy/regs.h"

uint32_t phy_force_rx_gain(uint32_t enable, uint32_t gain)
{
    volatile uint32_t *const reg = (volatile uint32_t *)(uintptr_t)(PHY_AGC_BASE + 0x2cu);
    uint32_t value = *reg;

    *reg = (value & 0x00ffffffu) | (gain << 24);

    value = *reg;
    value = (value & 0xff7fffffu) | ((enable & 1u) << 23);
    *reg = value;

    return value;
}
