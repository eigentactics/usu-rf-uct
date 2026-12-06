/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

/* The original leaves a0 unchanged, so preserve it through the return. */
__attribute__((naked))
uint32_t r_lld_reset_reg(void)
{
    __asm__ volatile (
        "li a5, 0x60031000\n\t"
        "li a4, 0x00200408\n\t"
        "sw a4, 0x90(a5)\n\t"
        "li a4, 0x00020407\n\t"
        "sw a4, 0x94(a5)\n\t"
        "li a4, 0x0f020407\n\t"
        "sw a4, 0x98(a5)\n\t"
        "li a4, 0x0a020008\n\t"
        "sw a4, 0x9c(a5)\n\t"
        "li a4, 0x60011000\n\t"
        "lw a5, 0x4c(a4)\n\t"
        "ori a5, a5, 4\n\t"
        "sw a5, 0x4c(a4)\n\t"
        "ret\n\t"
    );
}
