/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void **g_osi_funcs_p;

__attribute__((naked))
uint32_t mesh_create_task(void)
{
    /* Forward the incoming argument registers, replacing only a3 with zero. */
    __asm__ volatile (
        "lui   a3, %hi(g_osi_funcs_p)\n\t"
        "lw    a3, %lo(g_osi_funcs_p)(a3)\n\t"
        "addi  sp, sp, -16\n\t"
        "sw    ra, 12(sp)\n\t"
        "lw    a7, 144(a3)\n\t"
        "li    a3, 0\n\t"
        "jalr  ra, 0(a7)\n\t"
        "lw    ra, 12(sp)\n\t"
        "addi  a0, a0, -1\n\t"
        "snez  a0, a0\n\t"
        "neg   a0, a0\n\t"
        "addi  sp, sp, 16\n\t"
        "ret\n\t"
    );
}
