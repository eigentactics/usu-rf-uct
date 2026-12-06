/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include "phy/regs.h"

#define MMIO32(address) (*(volatile uint32_t *)(uintptr_t)(address))

uint32_t phy_freq_correct(uint32_t enable, uint32_t correction)
{
    uint32_t result = 0;
    uint32_t quotient = 0;
    uint32_t band = 31;

    if (enable != 0) {
        uint32_t bits = correction << 1;
        int32_t doubled = (bits & 0x80000000u)
                        ? -1 - (int32_t)~bits
                        : (int32_t)bits;
        quotient = (uint32_t)(doubled / 5);

        MMIO32((DR_REG_BB_BASE + 0x30u)) = (MMIO32((DR_REG_BB_BASE + 0x30u)) & 0xfffffc00u) | 250u;
        MMIO32(FE_GEN_CTRL) = (MMIO32(FE_GEN_CTRL) & 0xfffffe00u) | 250u;
        MMIO32((DR_REG_FE_BASE + 0x70u)) &= 0xbfffffffu;

        result = (MMIO32((DR_REG_FE_BASE + 0x64u)) & 0xfff00000u) | 1000000u;
        MMIO32((DR_REG_FE_BASE + 0x64u)) = result;
        MMIO32((DR_REG_FE_BASE + 0x68u)) = (MMIO32((DR_REG_FE_BASE + 0x68u)) & 0xfff00000u)
                           | (1000000u + quotient);

        if (doubled > 504)
            band = 2;
        else if (doubled < -504)
            band = 61;
    } else {
        MMIO32((DR_REG_BB_BASE + 0x30u)) &= 0xfffffc00u;
        MMIO32(FE_GEN_CTRL) &= 0xfffffe00u;
        MMIO32((DR_REG_FE_BASE + 0x70u)) |= 0x40000000u;
    }

    MMIO32((PHY_BRX_BASE + 0x50u)) = (MMIO32((PHY_BRX_BASE + 0x50u)) & 0xffff81ffu) | (band << 9);
    MMIO32((PHY_BRX_BASE + 0x50u)) = (MMIO32((PHY_BRX_BASE + 0x50u)) & 0xfffffe00u)
                       | (quotient & 0x1ffu);
    MMIO32((DR_REG_NRX_BASE + 0x98u)) = (MMIO32((DR_REG_NRX_BASE + 0x98u)) & 0xfffffc00u)
                       | (quotient & 0x3ffu);

    return result;
}
