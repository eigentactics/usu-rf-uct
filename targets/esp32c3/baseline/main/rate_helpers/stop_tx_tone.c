/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include "phy/regs.h"

#define MMIO32(addr) (*(volatile uint32_t *)(uintptr_t)(addr))

uint32_t stop_tx_tone(uint32_t mode)
{
    if (mode == 1 || (mode != 2 && mode != 3))
        MMIO32((DR_REG_FE_BASE + 0x40u)) &= 0xfffbffffu;

    if (mode == 2 || (mode != 1 && mode != 3))
        MMIO32((DR_REG_FE_BASE + 0x44u)) &= 0xfffbffffu;

    if (mode == 3 || (mode != 1 && mode != 2))
        MMIO32((DR_REG_FE_BASE + 0x4cu)) &= 0xfffbffffu;

    MMIO32(DR_REG_FE_BASE) |= 0x04000000u;
    MMIO32((DR_REG_FE_BASE + 0x1e4u)) &= 0xfffffbffu;

    return mode;
}
