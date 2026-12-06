/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include "phy/regs.h"

uint32_t phy_set_11b_param(void);

/*
 * The original leaves a0 unchanged. Bind a C parameter to the incoming
 * a0 through the RV32 ABI so the implementation can return it unchanged.
 */
uint32_t phy_set_11b_param_impl(uint32_t incoming_a0)
    __asm__("phy_set_11b_param");

uint32_t phy_set_11b_param_impl(uint32_t incoming_a0)
{
    volatile uint32_t *const reg90 = (volatile uint32_t *)(uintptr_t)(PHY_AGC_BASE + 0x90u);
    volatile uint32_t *const reg30 = (volatile uint32_t *)(uintptr_t)(PHY_AGC_BASE + 0x30u);
    volatile uint32_t *const reg10c = (volatile uint32_t *)(uintptr_t)(PHY_AGC_BASE + 0x10cu);

    *reg90 = (*reg90 & 0xfff07fffu) | 0x00078000u;
    *reg30 = *reg30 & 0xbfffffffu;
    *reg10c = (*reg10c & 0xff00ffffu) | 0x00d20000u;

    return incoming_a0;
}
