/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include "phy/regs.h"

#define MMIO32(addr) (*(volatile uint32_t *)(uintptr_t)(addr))

__attribute__((section(".iram1")))
uint32_t rom_agc_reg_init(uint32_t a0, uint32_t a1)
{
    uint32_t adjusted = a0 - 3u;
    uint32_t reg;

    reg = MMIO32((PHY_AGC_BASE + 0x13cu));
    MMIO32((PHY_AGC_BASE + 0x13cu)) =
        (reg & 0xfe03ffffu) | ((adjusted << 18) & 0x01fc0000u);

    reg = MMIO32((PHY_AGC_BASE + 0x94u));
    MMIO32((PHY_AGC_BASE + 0x94u)) =
        (reg & 0xfffffe03u) | ((adjusted << 2) & 0x000001fcu);

    MMIO32((PHY_AGC_BASE + 0xa4u)) = (a1 << 15) | 0x2346u;

    reg = MMIO32((PHY_AGC_BASE + 0x2cu));
    uint32_t result =
        ((a0 << 8) & 0xcd007f00u) | (reg & 0x007f80ffu) | 0x32800000u;
    MMIO32((PHY_AGC_BASE + 0x2cu)) = result;

    reg = MMIO32((PHY_AGC_BASE + 0x2cu));
    MMIO32((PHY_AGC_BASE + 0x2cu)) = reg & 0xff7fffffu;

    reg = MMIO32((PHY_AGC_BASE + 0x5cu));
    MMIO32((PHY_AGC_BASE + 0x5cu)) = (reg & 0xfff80000u) | 0x0bb8u;

    reg = MMIO32((PHY_AGC_BASE + 0x134u));
    MMIO32((PHY_AGC_BASE + 0x134u)) = (reg & 0xfffff00fu) | 0x0a60u;

    return result;
}
