/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint8_t sch_slice_env[];
extern void **r_ip_funcs_p;
extern void **r_plf_funcs_p;

static const char fg_add_source[] __asm__("r_sch_slice_fg_add_source")
    __attribute__((used)) = "sch_slice.c";

/* Keep the callback arguments and return value in their original ABI
   registers, including after the diagnostic callback. */
__attribute__((naked))
uint32_t r_sch_slice_fg_add(uint32_t, uint32_t)
{
    __asm__(
        "lui   a5, %hi(sch_slice_env)\n"
        "addi  a5, a5, %lo(sch_slice_env)\n"
        "lbu   a4, 0(a5)\n"
        "li    a3, 1\n"
        "sll   a3, a3, a0\n"
        "or    a4, a4, a3\n"
        "sb    a4, 0(a5)\n"
        "li    a4, 2\n"
        "bne   a0, a4, 1f\n"
        "sw    a1, 4(a5)\n"
        "j     2f\n"

        "1:\n"
        "lui   a5, %hi(r_plf_funcs_p)\n"
        "lw    a5, %lo(r_plf_funcs_p)(a5)\n"
        "addi  sp, sp, -16\n"
        "sw    ra, 12(sp)\n"
        "lw    a5, 8(a5)\n"
        "li    a0, 0\n"
        "lui   a1, %hi(r_sch_slice_fg_add_source)\n"
        "addi  a1, a1, %lo(r_sch_slice_fg_add_source)\n"
        "li    a2, 436\n"
        "jalr  ra, 0(a5)\n"
        "lw    ra, 12(sp)\n"
        "addi  sp, sp, 16\n"

        "2:\n"
        "lui   a5, %hi(r_ip_funcs_p)\n"
        "lw    a5, %lo(r_ip_funcs_p)(a5)\n"
        "lw    a5, 1820(a5)\n"
        "jr    a5\n"
    );
}
