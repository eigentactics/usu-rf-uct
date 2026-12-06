/*
 * SPDX-FileCopyrightText: Espressif Systems (Shanghai) CO LTD
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 * Derived from Espressif ESP-IDF v6.1.1 (prebuilt radio libraries or linker scripts); modified. See NOTICE.
 */
#include <stdint.h>

extern uint32_t evtcntl_fsm_print_start_v9;
extern uint32_t evtcntl_fsm_data_last_v9;
extern uint32_t evtcntl_6_repeat;

/* The original leaves a0 unchanged, including on every early return. */
__attribute__((naked))
uint32_t rw_evtv9_cntl_fsm_print(void)
{
    __asm__(
        "lui   a5, 0x60031\n"
        "lw    a4, 80(a5)\n"
        "ori   a4, a4, 128\n"
        "sw    a4, 80(a5)\n"
        "lw    a4, 80(a5)\n"
        "andi  a4, a4, -64\n"
        "ori   a4, a4, 1\n"
        "sw    a4, 80(a5)\n"

        "lui   a4, %hi(evtcntl_fsm_print_start_v9)\n"
        "addi  a4, a4, %lo(evtcntl_fsm_print_start_v9)\n"
        "lw    a5, 84(a5)\n"
        "lw    a3, 0(a4)\n"
        "andi  a5, a5, 31\n"
        "bnez  a3, 1f\n"
        "li    a3, 1\n"
        "sw    a3, 0(a4)\n"

        "1:\n"
        "lui   a4, %hi(evtcntl_fsm_data_last_v9)\n"
        "sw    a5, %lo(evtcntl_fsm_data_last_v9)(a4)\n"
        "addi  a5, a5, -6\n"
        "li    a4, 1\n"
        "bltu  a4, a5, 2f\n"

        "lui   a5, %hi(evtcntl_6_repeat)\n"
        "addi  a5, a5, %lo(evtcntl_6_repeat)\n"
        "lw    a4, 0(a5)\n"
        "li    a3, 999\n"
        "addi  a4, a4, 1\n"
        "sw    a4, 0(a5)\n"
        "bgeu  a3, a4, 2f\n"

        "lui   a3, 0x60031\n"
        "lw    a4, 0(a3)\n"
        "lui   a2, 0x4000\n"
        "or    a4, a4, a2\n"
        "sw    a4, 0(a3)\n"
        "sw    zero, 0(a5)\n"

        "2:\n"
        "ret\n"
    );
}
