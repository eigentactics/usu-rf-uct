/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint32_t evtmgmt_fsm_print_start_v9;
extern uint32_t evtmgmt_fsm_data_last_v9;

/* The original leaves a0 unchanged, so preserve it through the return. */
__attribute__((naked))
uint32_t rw_evtv9_mgmt_fsm_print(void)
{
    __asm__ volatile (
        "lui  a5, 0x60031\n\t"
        "lw   a4, 80(a5)\n\t"
        "ori  a4, a4, 128\n\t"
        "sw   a4, 80(a5)\n\t"
        "lw   a4, 80(a5)\n\t"
        "andi a4, a4, -64\n\t"
        "sw   a4, 80(a5)\n\t"
        "lw   a5, 84(a5)\n\t"
        "lui  a4, %hi(evtmgmt_fsm_print_start_v9)\n\t"
        "addi a4, a4, %lo(evtmgmt_fsm_print_start_v9)\n\t"
        "lw   a3, 0(a4)\n\t"
        "srli a5, a5, 4\n\t"
        "andi a5, a5, 7\n\t"
        "bnez a3, 1f\n\t"
        "li   a3, 1\n\t"
        "sw   a3, 0(a4)\n\t"
        "1:\n\t"
        "lui  a4, %hi(evtmgmt_fsm_data_last_v9)\n\t"
        "sw   a5, %lo(evtmgmt_fsm_data_last_v9)(a4)\n\t"
        "ret\n\t"
    );
}
