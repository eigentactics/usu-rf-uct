/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

#include "phy/phy_param.h"

/* The original leaves a0 unchanged, so preserve it through the return. */
__attribute__((naked))
uint32_t get_txcap_data(void)
{
    __asm__ volatile(
        "la   a4, phy_param\n\t"
        "lbu  a3, 498(a4)\n\t"
        "srli a5, a3, 2\n\t"
        "li   a2, 2\n\t"
        "bgeu a2, a5, 1f\n\t"
        "mv   a5, a2\n\t"
        "1:\n\t"
        "li   a3, 3\n\t"
        "mul  a5, a5, a3\n\t"
        "lbu  a2, 189(a4)\n\t"
        "andi a2, a2, -16\n\t"
        "add  a5, a5, a4\n\t"
        "lbu  a1, 345(a5)\n\t"
        "lbu  a3, 346(a5)\n\t"
        "lbu  a5, 344(a5)\n\t"
        "or   a2, a2, a5\n\t"
        "slli a5, a3, 4\n\t"
        "or   a5, a5, a1\n\t"
        "sb   a2, 189(a4)\n\t"
        "sb   a5, 190(a4)\n\t"
        "ret\n\t"
    );
}
