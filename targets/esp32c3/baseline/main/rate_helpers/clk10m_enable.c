/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

/* The original leaves a0 unchanged, so the return is the incoming a0. */
__attribute__((naked))
uint32_t clk10m_enable(void)
{
    __asm__ volatile (
        "lui  a4, 0x600c0\n\t"
        "lw   a5, 88(a4)\n\t"
        "lui  a3, 0xfffff\n\t"
        "addi a3, a3, 1023\n\t"
        "andi a5, a5, -1024\n\t"
        "ori  a5, a5, 3\n\t"
        "sw   a5, 88(a4)\n\t"
        "lw   a5, 88(a4)\n\t"
        "and  a5, a5, a3\n\t"
        "sw   a5, 88(a4)\n\t"
        "ret"
    );
}
