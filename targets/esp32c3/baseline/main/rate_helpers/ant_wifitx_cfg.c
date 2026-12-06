/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include "phy/regs.h"

uint32_t ant_wifitx_cfg(uint32_t first, uint32_t second)
{
    volatile uint32_t *const reg =
        (volatile uint32_t *)(uintptr_t)(DR_REG_FE_BASE + 0xb0u);
    uint32_t value = *reg;
    uint32_t result = first << 8;

    *reg = (value & 0xffff00ffu) | result;
    value = *reg;
    *reg = (value & 0xff00ffffu) | (second << 16);

    return result;
}
