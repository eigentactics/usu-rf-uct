/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include "phy/regs.h"

extern uint32_t btbb_wifi_bb_cfg2(uint32_t);
extern uint32_t rx_agc_reg_opt(uint32_t);

#define MMIO32(addr) (*(volatile uint32_t *)(uintptr_t)(addr))

__attribute__((section(".iram1")))
uint32_t rx_11b_opt(uint32_t enable)
{
    uint32_t value = MMIO32((PHY_AGC_BASE + 0x44u));

    if (enable != 0u) {
        MMIO32((PHY_AGC_BASE + 0x44u)) = value | 0x003f0000u;
        value = MMIO32((PHY_AGC_BASE + 0x44u));
        MMIO32((PHY_AGC_BASE + 0x44u)) = (value & 0xffffc0ffu) | 0x00002100u;

        value = MMIO32((PHY_AGC_BASE + 0x124u));
        MMIO32((PHY_AGC_BASE + 0x124u)) = (value & 0xffff03ffu) | 0x00008400u;
        value = MMIO32((PHY_AGC_BASE + 0x124u));
        MMIO32((PHY_AGC_BASE + 0x124u)) = (value & 0xfffffff0u) | 3u;

        value = MMIO32((PHY_BRX_BASE + 0x4u));
        value = (value & 0xffff0fffu) | 0x00009000u;
    } else {
        MMIO32((PHY_AGC_BASE + 0x44u)) = (value & 0xffc0ffffu) | 0x003e0000u;
        value = MMIO32((PHY_AGC_BASE + 0x44u));
        MMIO32((PHY_AGC_BASE + 0x44u)) = (value & 0xffffc0ffu) | 0x00001800u;

        value = MMIO32((PHY_AGC_BASE + 0x124u));
        MMIO32((PHY_AGC_BASE + 0x124u)) = (value & 0xffff03ffu) | 0x00006000u;
        value = MMIO32((PHY_AGC_BASE + 0x124u));
        MMIO32((PHY_AGC_BASE + 0x124u)) = (value & 0xfffffff0u) | 4u;

        value = MMIO32((PHY_BRX_BASE + 0x4u));
        value = (value & 0xffff0fffu) | 0x00006000u;
    }

    MMIO32((PHY_BRX_BASE + 0x4u)) = value;

    value = MMIO32((PHY_AGC_BASE + 0x104u));
    MMIO32((PHY_AGC_BASE + 0x104u)) = (value & 0xfffffe00u) | 0x000001c8u;

    value = MMIO32(SYSCON_WIFI_BB_CFG_2_REG);
    MMIO32(SYSCON_WIFI_BB_CFG_2_REG) = value | 0x00020000u;

    return rx_agc_reg_opt(btbb_wifi_bb_cfg2(enable));
}

#undef MMIO32
