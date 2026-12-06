/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

#include "phy/phy_param.h"

/* The original leaves a0 unchanged, so it returns the incoming contents
   of a0 rather than a value defined by the C prototype. */
__attribute__((naked))
uint32_t phy_get_i2c_data(void)
{
    __asm__ volatile (
        "lui  a5, %hi(phy_param)\n\t"
        "addi a5, a5, %lo(phy_param)\n\t"
        "li   a4, 27\n\t"
        "sb   a4, 189(a5)\n\t"
        "li   a4, 0x0877\n\t"
        "sh   a4, 190(a5)\n\t"
        "li   a4, 0x5f080aa4\n\t"
        "sw   a4, 192(a5)\n\t"
        "li   a4, 0x7f05740a\n\t"
        "sw   a4, 196(a5)\n\t"
        "li   a4, 0x3f02f000\n\t"
        "sw   a4, 200(a5)\n\t"
        "li   a4, 0x410ff3a8\n\t"
        "sw   a4, 204(a5)\n\t"
        "li   a4, 38\n\t"
        "sb   a4, 208(a5)\n\t"
        "ret"
    );
}
