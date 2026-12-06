/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include "phy/regs.h"

uint32_t rom1_get_i2c_hostid(uint32_t block)
{
    uint32_t index = (block - 98u) & 0xffu;
    uint32_t hostid = index <= 9u ? ((0x227u >> index) & 1u) : 0u;

    volatile uint32_t *reg = (volatile uint32_t *)(uintptr_t)ANA_CONFIG2_REG;
    uint32_t value = *reg;
    *reg = (value & 0xfffe000fu) | 0x0001fe00u;

    return hostid;
}
