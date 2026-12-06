/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint32_t coex_print_start_v9;
extern uint32_t coex_data_last_v9;

/* The original leaves a0 unchanged, so preserve it even on entry
   through the no-argument prototype. */
__attribute__((naked))
uint32_t rw_evtv9_coex_print(void)
{
    __asm__(
        "lui  a5, 0x60031\n\t"
        "lw   a4, 80(a5)\n\t"
        "ori  a4, a4, 128\n\t"
        "sw   a4, 80(a5)\n\t"
        "lw   a4, 80(a5)\n\t"
        "andi a4, a4, -64\n\t"
        "ori  a4, a4, 30\n\t"
        "sw   a4, 80(a5)\n\t"
        "lw   a4, 84(a5)\n\t"
        "lui  a5, %hi(coex_print_start_v9)\n\t"
        "addi a5, a5, %lo(coex_print_start_v9)\n\t"
        "lw   a3, 0(a5)\n\t"
        "andi a4, a4, 255\n\t"
        "bnez a3, 1f\n\t"
        "li   a3, 1\n\t"
        "sw   a3, 0(a5)\n\t"
        "1:\n\t"
        "lui  a5, %hi(coex_data_last_v9)\n\t"
        "sw   a4, %lo(coex_data_last_v9)(a5)\n\t"
        "ret\n\t"
    );
}
