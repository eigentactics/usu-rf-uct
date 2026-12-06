/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint32_t le_error_print_start_v9;
extern uint32_t le_error_data_last_v9;

/* The original returns without writing a0. */
__attribute__((naked))
uint32_t rw_le_v9_error_print(void)
{
    __asm__ volatile (
        "lui  a5, 0x60031\n\t"
        "lw   a4, 96(a5)\n\t"
        "lui  a5, 0x800\n\t"
        "addi a5, a5, -1\n\t"
        "and  a4, a4, a5\n\t"
        "lui  a5, %hi(le_error_print_start_v9)\n\t"
        "addi a5, a5, %lo(le_error_print_start_v9)\n\t"
        "lw   a3, 0(a5)\n\t"
        "bnez a3, 1f\n\t"
        "li   a3, 1\n\t"
        "sw   a3, 0(a5)\n\t"
        "1:\n\t"
        "lui  a5, %hi(le_error_data_last_v9)\n\t"
        "sw   a4, %lo(le_error_data_last_v9)(a5)\n\t"
        "ret\n\t"
    );
}
