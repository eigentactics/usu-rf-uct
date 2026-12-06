/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include "phy/regs.h"

void rfrx_sat_rst_part_1(void) __asm__("rfrx_sat_rst.part.1");

void rfrx_sat_rst_part_1(void)
{
    volatile uint32_t *const reg_68 =
        (volatile uint32_t *)(uintptr_t)(PHY_AGC_BASE + 0x68u);
    volatile uint32_t *const reg_5c =
        (volatile uint32_t *)(uintptr_t)(PHY_AGC_BASE + 0x5cu);
    uint32_t value;

    *reg_68 = 0x00000404u;

    value = *reg_5c;
    *reg_5c = value | 0xd1080000u;

    value = *reg_5c;
    *reg_5c = (value & 0xfff80000u) | 0x00000800u;
}
