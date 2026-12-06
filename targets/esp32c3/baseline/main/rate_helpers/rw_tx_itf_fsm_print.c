/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint32_t tx_itf_print_start_v9;
extern uint32_t tx_itf_data_last_v9;

/* The original leaves a0 unchanged, so the return is the incoming a0. */
__attribute__((naked))
uint32_t rw_tx_itf_fsm_print(void)
{
    __asm__(
        "lui a5, 0x60011\n\t"
        "lw a4, 124(a5)\n\t"
        "lui a5, %hi(tx_itf_print_start_v9)\n\t"
        "addi a5, a5, %lo(tx_itf_print_start_v9)\n\t"
        "lw a3, 0(a5)\n\t"
        "srli a4, a4, 28\n\t"
        "bnez a3, 1f\n\t"
        "li a3, 1\n\t"
        "sw a3, 0(a5)\n\t"
        "1:\n\t"
        "lui a5, %hi(tx_itf_data_last_v9)\n\t"
        "sw a4, %lo(tx_itf_data_last_v9)(a5)\n\t"
        "ret\n\t"
    );
}
