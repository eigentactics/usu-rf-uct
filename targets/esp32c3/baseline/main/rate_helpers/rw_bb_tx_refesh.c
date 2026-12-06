/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint32_t bt_tx_num;

/* The original leaves a0 unchanged on both paths. */
__attribute__((naked))
uint32_t rw_bb_tx_refesh(void)
{
    __asm__ volatile (
        "lui  a5, 0x60011\n\t"
        "lw   a4, 0x88(a5)\n\t"
        "slli a3, a4, 14\n\t"
        "bgez a3, 1f\n\t"
        "lw   a4, 0x90(a5)\n\t"
        "lui  a3, 0x20\n\t"
        "or   a4, a4, a3\n\t"
        "sw   a4, 0x90(a5)\n\t"
        "lui  a5, %hi(bt_tx_num)\n\t"
        "addi a5, a5, %lo(bt_tx_num)\n\t"
        "lw   a4, 0(a5)\n\t"
        "addi a4, a4, 1\n\t"
        "sw   a4, 0(a5)\n\t"
        "1:\n\t"
        "ret\n\t"
    );
}
