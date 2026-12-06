/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void **r_modules_funcs_p;

/* The entry point forwards the incoming a0-a2 despite its void prototype. */
__attribute__((naked))
uint32_t r_ke_msg_send_basic(void)
{
    __asm__(
        "addi sp, sp, -16\n\t"
        "sw s0, 8(sp)\n\t"
        "lui s0, %hi(r_modules_funcs_p)\n\t"
        "lw a5, %lo(r_modules_funcs_p)(s0)\n\t"
        "sw ra, 12(sp)\n\t"
        "li a3, 0\n\t"
        "lw a5, 200(a5)\n\t"
        "jalr ra, 0(a5)\n\t"
        "lw a5, %lo(r_modules_funcs_p)(s0)\n\t"
        "lw s0, 8(sp)\n\t"
        "lw ra, 12(sp)\n\t"
        "lw a5, 224(a5)\n\t"
        "addi sp, sp, 16\n\t"
        "jr a5\n\t"
    );
}
