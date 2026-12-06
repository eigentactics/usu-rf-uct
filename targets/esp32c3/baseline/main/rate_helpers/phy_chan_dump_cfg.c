/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include "phy/regs.h"

uint32_t phy_chan_dump_cfg(uint32_t a0, uint32_t a1, uint32_t a2,
                          uint32_t a3, uint32_t a4)
{
    volatile uint32_t *const reg = (volatile uint32_t *)(uintptr_t)(DR_REG_NRX_BASE + 0x10cu);

    uint32_t value = *reg;
    *reg = (value & ~0x08u) | ((a0 & 1u) << 3);

    const uint32_t result = *reg;
    *reg = (result & ~0xf0u) | ((a1 & 0x0fu) << 4);

    value = *reg;
    *reg = (value & ~0x02u) | ((a2 & 1u) << 1);

    value = *reg;
    *reg = (value & ~0x01u) | (a3 & 1u);

    value = *reg;
    *reg = (value & ~0x04u) | ((a4 & 1u) << 2);

    return result;
}
