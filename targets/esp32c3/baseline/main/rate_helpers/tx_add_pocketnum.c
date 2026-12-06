/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint32_t PSDU0_OFFSET;
extern uint32_t tx_pocket_num;
extern uint16_t rx_ack_num;

/* The original leaves a0 unchanged, so preserve it at the ABI boundary. */
__attribute__((naked))
uint32_t tx_add_pocketnum(void)
{
    __asm__ volatile (
        "lui  a5, %hi(PSDU0_OFFSET)\n\t"
        "lui  a4, %hi(tx_pocket_num)\n\t"
        "lw   a3, %lo(PSDU0_OFFSET)(a5)\n\t"
        "lhu  a5, %lo(tx_pocket_num)(a4)\n\t"
        "lui  a2, %hi(rx_ack_num)\n\t"
        "addi a2, a2, %lo(rx_ack_num)\n\t"
        "bnez a5, 1f\n\t"
        "sh   zero, 0(a2)\n\t"
        "1:\n\t"
        "lhu  a2, 0(a2)\n\t"
        "slli a1, a5, 4\n\t"
        "sb   a1, 22(a3)\n\t"
        "srli a1, a5, 4\n\t"
        "addi a5, a5, 1\n\t"
        "sb   a1, 23(a3)\n\t"
        "slli a5, a5, 16\n\t"
        "srli a1, a2, 8\n\t"
        "sb   a1, 32(a3)\n\t"
        "sb   a2, 33(a3)\n\t"
        "srli a5, a5, 16\n\t"
        "lui  a3, 1\n\t"
        "bgeu a5, a3, 2f\n\t"
        "sh   a5, %lo(tx_pocket_num)(a4)\n\t"
        "ret\n\t"
        "2:\n\t"
        "sh   zero, %lo(tx_pocket_num)(a4)\n\t"
        "ret\n\t"
    );
}
