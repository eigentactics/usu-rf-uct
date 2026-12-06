/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

uint32_t txon_set_part_6(void) __asm__("txon_set.part.6");

__attribute__((naked))
uint32_t txon_set_part_6(void)
{
    /* The original leaves a0 unchanged, returning its incoming value. */
    __asm__ volatile (
        "lui  a5, 0x60006\n\t"
        "lw   a4, 0x110(a5)\n\t"
        "lui  a3, 0x3\n\t"
        "or   a4, a4, a3\n\t"
        "sw   a4, 0x110(a5)\n\t"

        "lw   a4, 0x110(a5)\n\t"
        "lui  a3, 0x1\n\t"
        "addi a3, a3, -1024\n\t"
        "andi a4, a4, -769\n\t"
        "ori  a4, a4, 512\n\t"
        "sw   a4, 0x110(a5)\n\t"

        "lw   a4, 0x110(a5)\n\t"
        "or   a4, a4, a3\n\t"
        "sw   a4, 0x110(a5)\n\t"
        "ret"
    );
}
