/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include "phy/regs.h"

uint32_t ant_wifirx_cfg(uint32_t arg0, uint32_t arg1, uint32_t arg2)
{
    volatile uint32_t *const ant = (volatile uint32_t *)(uintptr_t)(PHY_AGC_BASE + 0x11cu);
    volatile uint32_t *const cfg0 = (volatile uint32_t *)(uintptr_t)(DR_REG_FE_BASE + 0xb0u);
    volatile uint32_t *const cfg1 = (volatile uint32_t *)(uintptr_t)(DR_REG_FE_BASE + 0xb4u);
    uint32_t value;
    uint32_t result;

    value = *ant;
    *ant = (value & 0xfffffffdu) | ((arg0 << 1) & 2u);

    value = *cfg0;
    result = (value & 0x00ffffffu) | (arg1 << 24);
    *cfg0 = result;

    value = *cfg1;
    *cfg1 = (value & 0xffffff00u) | arg1;

    value = *cfg1;
    *cfg1 = (value & 0xffff00ffu) | (arg2 << 8);

    value = *cfg1;
    *cfg1 = (value & 0xff00ffffu) | (arg2 << 16);

    return result;
}
