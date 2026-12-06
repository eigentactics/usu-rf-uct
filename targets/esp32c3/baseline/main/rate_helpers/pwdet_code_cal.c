/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include "phy/phy_param.h"

__attribute__((naked))
uint32_t pwdet_code_cal(void)
{
    /* The fast path returns the incoming a0 unchanged. The slow path
       returns the a0 left by txcal_work_mode. */
    __asm__ volatile (
        "addi sp, sp, -16\n\t"
        "sw s0, 8(sp)\n\t"
        "lui s0, %hi(phy_param)\n\t"
        "addi s0, s0, %lo(phy_param)\n\t"
        "lw a5, 288(s0)\n\t"
        "sw ra, 12(sp)\n\t"
        "slli a4, a5, 7\n\t"
        "bltz a4, 1f\n\t"
        "call txcal_debuge_mode\n\t"
        "li a0, 120\n\t"
        "call pwdet_ref_code\n\t"
        "call txcal_work_mode\n\t"
        "lw a5, 288(s0)\n\t"
        "lui a4, 0x1000\n\t"
        "or a5, a5, a4\n\t"
        "sw a5, 288(s0)\n\t"
        "1:\n\t"
        "lw ra, 12(sp)\n\t"
        "lw s0, 8(sp)\n\t"
        "addi sp, sp, 16\n\t"
        "ret"
    );
}
