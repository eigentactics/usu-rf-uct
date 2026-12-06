/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

__attribute__((naked))
uint32_t test_delay_us(void)
{
    /* The original consumes the incoming a0 despite the void prototype.
       The final tail call also passes through ets_delay_us's raw a0. */
    __asm__ volatile (
        "addi sp, sp, -16\n\t"
        "sw s0, 8(sp)\n\t"
        "sw s1, 4(sp)\n\t"
        "sw ra, 12(sp)\n\t"
        "sw s2, 0(sp)\n\t"
        "li s0, 60000\n\t"
        "li s1, -60000\n\t"
        "1:\n\t"
        "add s2, a0, s1\n\t"
        "blez s2, 2f\n\t"
        "mv a0, s0\n\t"
        "call ets_delay_us\n\t"
        "mv a0, s2\n\t"
        "j 1b\n\t"
        "2:\n\t"
        "lw s0, 8(sp)\n\t"
        "lw ra, 12(sp)\n\t"
        "lw s1, 4(sp)\n\t"
        "lw s2, 0(sp)\n\t"
        "slli a0, a0, 16\n\t"
        "srli a0, a0, 16\n\t"
        "addi sp, sp, 16\n\t"
        "tail ets_delay_us\n\t"
    );
}
