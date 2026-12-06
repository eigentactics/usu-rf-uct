/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include "btdm/placement.h"

extern void **r_osi_funcs_p;

__attribute__((naked, section(C3_BTDM_SECTION(".iram1.3", ".text.r_rwip_timer_hus_handler_hack"))))
uint32_t r_rwip_timer_hus_handler_hack(void)
{
    /* Leave a0 untouched between calls and return the tail callback's a0. */
    __asm__ volatile (
        "addi sp, sp, -16\n\t"
        "sw s0, 8(sp)\n\t"
        "sw ra, 12(sp)\n\t"
        "lui s0, %hi(r_osi_funcs_p)\n\t"
        "lw a5, %lo(r_osi_funcs_p)(s0)\n\t"
        "lw a5, 20(a5)\n\t"
        "jalr ra, 0(a5)\n\t"
        "call r_rwip_timer_hus_handler\n\t"
        "lw a5, %lo(r_osi_funcs_p)(s0)\n\t"
        "lw s0, 8(sp)\n\t"
        "lw ra, 12(sp)\n\t"
        "lw a5, 24(a5)\n\t"
        "addi sp, sp, 16\n\t"
        "jr a5\n\t"
    );
}
