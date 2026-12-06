/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

__attribute__((naked))
uint32_t open_pwr_domain(void)
{
    /* The original leaves the incoming return register (a0) unchanged. */
    __asm__(
        "lui  a5, 0x60008\n\t"
        "lw   a4, 0x88(a5)\n\t"
        "lui  a3, 0xfffe0\n\t"
        "addi a3, a3, -1\n\t"
        "and  a4, a4, a3\n\t"
        "sw   a4, 0x88(a5)\n\t"
        "lw   a4, 0x8c(a5)\n\t"
        "lui  a3, 0xf0000\n\t"
        "addi a3, a3, -1\n\t"
        "and  a4, a4, a3\n\t"
        "sw   a4, 0x8c(a5)\n\t"
        "lw   a4, 0x88(a5)\n\t"
        "lui  a3, 0xfffff\n\t"
        "addi a3, a3, 2047\n\t"
        "and  a4, a4, a3\n\t"
        "sw   a4, 0x88(a5)\n\t"
        "lw   a4, 0x8c(a5)\n\t"
        "lui  a3, 0xffc00\n\t"
        "addi a3, a3, -1\n\t"
        "and  a4, a4, a3\n\t"
        "sw   a4, 0x8c(a5)\n\t"
        "ret\n\t"
    );
}
