/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

uint32_t r_bt_bb_restart_hw_recorrect(void)
{
    /* The original leaves a0 unchanged, so the return value is its entry value. */
    register uint32_t result __asm__("a0");

    __asm__ volatile (
        "lui  a5, 0x60012\n\t"
        "addi a5, a5, -1944\n\t"
        "lw   a4, 0(a5)\n\t"
        "lui  a3, 0xffffe\n\t"
        "addi a3, a3, 2015\n\t"
        "and  a4, a4, a3\n\t"
        "sw   a4, 0(a5)\n\t"
        "lw   a4, 0(a5)\n\t"
        "lui  a3, 0x2\n\t"
        "addi a3, a3, -2016\n\t"
        "or   a4, a4, a3\n\t"
        "sw   a4, 0(a5)"
        : "=r" (result)
        :
        : "a3", "a4", "a5", "memory"
    );

    return result;
}
