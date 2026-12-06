/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void **r_modules_funcs_p;

__attribute__((naked))
uint32_t r_h4tl_read_payl(void *ctx)
{
    /* Preserve incoming a1 and let the tail callee return directly. */
    __asm__(
        "li a5, 2\n\t"
        "sb a5, 20(a0)\n\t"
        "lui a5, %hi(r_modules_funcs_p)\n\t"
        "lw a4, %lo(r_modules_funcs_p)(a5)\n\t"
        "lw a5, 0(a0)\n\t"
        "mv a3, a0\n\t"
        "lw a2, 132(a4)\n\t"
        "lw a5, 0(a5)\n\t"
        "lw a0, 4(a0)\n\t"
        "jr a5\n\t"
    );
}
