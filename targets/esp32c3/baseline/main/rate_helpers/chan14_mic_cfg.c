/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include "phy/phy_param.h"
#include "phy/regs.h"

extern uint32_t phy_set_most_tpw(int32_t);

uint32_t chan14_mic_cfg(uint32_t mode)
{
    volatile uint32_t *const reg = (volatile uint32_t *)(uintptr_t)(uint32_t)PHY_BBTX_BASE;
    uint32_t value = *reg;
    uint8_t power;

    if (mode == 1u) {
        *reg = (value & 0xffff9fffu) | 0x2000u;
        power = phy_param.chan14_mic_power;
    } else {
        *reg = value | 0x6000u;
        power = phy_param.most_tpw;
    }

    return phy_set_most_tpw((int32_t)power - (power >= 128u ? 256 : 0));
}
