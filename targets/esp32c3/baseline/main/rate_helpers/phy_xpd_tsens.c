/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include "phy/phy_param.h"

__attribute__((naked, section(".iram1")))
uint32_t phy_xpd_tsens(void)
{
    /* The nonzero path leaves incoming a0 intact; the call path returns
       whatever phy_set_tsens_power leaves in a0. */
    __asm__ volatile (
        "addi sp, sp, -16\n\t"
        "lui  a5, %hi(phy_param)\n\t"
        "sw   s0, 8(sp)\n\t"
        "sw   ra, 12(sp)\n\t"
        "addi s0, a5, %lo(phy_param)\n\t"
        "lbu  a4, 795(s0)\n\t"
        "bnez a4, 1f\n\t"
        "li   a0, 0\n\t"
        "call phy_set_tsens_power\n\t"
        "1:\n\t"
        "li   a5, 1\n\t"
        "sb   a5, 795(s0)\n\t"
        "lw   ra, 12(sp)\n\t"
        "lw   s0, 8(sp)\n\t"
        "addi sp, sp, 16\n\t"
        "ret\n\t"
    );
}
