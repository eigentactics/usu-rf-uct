/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint32_t p_lld_cca;
extern void **r_osi_funcs_p;

/*
 * The null path leaves the incoming a0 unchanged. The non-null path
 * leaves the final callback's a0 unchanged, even if the callback is void.
 */
__attribute__((naked))
uint32_t r_lld_cca_sw_free(void)
{
    __asm__ volatile (
        "addi sp, sp, -16\n\t"
        "sw s0, 8(sp)\n\t"
        "lui s0, %hi(p_lld_cca)\n\t"
        "lw a5, %lo(p_lld_cca)(s0)\n\t"
        "sw ra, 12(sp)\n\t"
        "sw s1, 4(sp)\n\t"
        "beqz a5, 2f\n\t"

        "lw a0, 40(a5)\n\t"
        "addi s0, s0, %lo(p_lld_cca)\n\t"
        "lui s1, %hi(r_osi_funcs_p)\n\t"
        "beqz a0, 1f\n\t"
        "lw a5, %lo(r_osi_funcs_p)(s1)\n\t"
        "lw a5, 124(a5)\n\t"
        "jalr ra, 0(a5)\n\t"
        "lw a5, 0(s0)\n\t"
        "sw zero, 40(a5)\n\t"

        "1:\n\t"
        "lw a5, %lo(r_osi_funcs_p)(s1)\n\t"
        "lw a0, 0(s0)\n\t"
        "lw a5, 124(a5)\n\t"
        "jalr ra, 0(a5)\n\t"
        "sw zero, 0(s0)\n\t"

        "2:\n\t"
        "lw ra, 12(sp)\n\t"
        "lw s0, 8(sp)\n\t"
        "lw s1, 4(sp)\n\t"
        "addi sp, sp, 16\n\t"
        "ret\n\t"
    );
}
