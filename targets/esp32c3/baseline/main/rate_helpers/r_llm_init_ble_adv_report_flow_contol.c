/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint8_t llm_le_adv_flow_env[];

uint32_t r_llm_init_ble_adv_report_flow_contol(uint32_t first, uint32_t second)
{
    register uint32_t arg0 __asm__("a0") = first;
    register uint32_t arg1 __asm__("a1") = second;

    /* When both arguments are nonzero, the original stores incoming a2,
       which is not represented in the two-argument C prototype. */
    __asm__ volatile (
        "li a4, 0\n\t"
        "beqz %[first], 1f\n\t"
        "beqz %[second], 2f\n\t"
        "li a4, 1\n\t"
        "j 3f\n\t"
        "1:\n\t"
        "li %[second], 0\n\t"
        "2:\n\t"
        "li a2, 0\n\t"
        "3:\n\t"
        "lui a5, %%hi(llm_le_adv_flow_env)\n\t"
        "addi a5, a5, %%lo(llm_le_adv_flow_env)\n\t"
        "sb a4, 2(a5)\n\t"
        "sh %[second], 0(a5)\n\t"
        "sw a2, 8(a5)\n\t"
        "sw zero, 4(a5)"
        : [second] "+r" (arg1)
        : [first] "r" (arg0)
        : "a2", "a4", "a5", "memory"
    );

    return arg0;
}
