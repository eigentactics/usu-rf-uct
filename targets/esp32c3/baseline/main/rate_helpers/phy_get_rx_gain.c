/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

#include "phy/phy_funcs.h"
#include "phy/phy_param.h"

/* The first callback receives the entry value of a0 unchanged. */
__attribute__((naked))
uint32_t phy_get_rx_gain(void)
{
    __asm__ volatile (
        "addi sp, sp, -16\n\t"
        "sw s0, 8(sp)\n\t"
        "sw ra, 12(sp)\n\t"
        "lui s0, %hi(g_phyFuns)\n\t"
        "lw a5, %lo(g_phyFuns)(s0)\n\t"
        "lw a5, 40(a5)\n\t"
        "li a1, 0\n\t"
        "li a2, -100\n\t"
        "jalr a5\n\t"

        "lw a5, %lo(g_phyFuns)(s0)\n\t"
        "slli a0, a0, 24\n\t"
        "srai a0, a0, 24\n\t"
        "addi a0, a0, 95\n\t"
        "lw a5, 40(a5)\n\t"
        "lui a4, %hi(phy_param + 502)\n\t"
        "lbu a1, %lo(phy_param + 502)(a4)\n\t"
        "li a2, 0\n\t"
        "jalr a5\n\t"

        "andi a0, a0, 255\n\t"
        "lw ra, 12(sp)\n\t"
        "lw s0, 8(sp)\n\t"
        "addi sp, sp, 16\n\t"
        "ret\n\t"
    );
}
