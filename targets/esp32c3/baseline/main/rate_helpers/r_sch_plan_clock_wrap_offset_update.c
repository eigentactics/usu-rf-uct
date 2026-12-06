/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint8_t sch_plan_env[];

__attribute__((naked))
uint32_t r_sch_plan_clock_wrap_offset_update(void)
{
    /* The original leaves the incoming value in a0 unchanged. */
    __asm__ volatile (
        "lui  a5, %hi(sch_plan_env)\n\t"
        "lw   a4, %lo(sch_plan_env)(a5)\n\t"
        "lui  a2, 0x10000\n\t"
        "1:\n\t"
        "beqz a4, 2f\n\t"
        "lw   a3, 4(a4)\n\t"
        "lw   a5, 8(a4)\n\t"
        "remu a1, a2, a3\n\t"
        "add  a5, a5, a3\n\t"
        "sub  a5, a5, a1\n\t"
        "remu a5, a5, a3\n\t"
        "sw   a5, 8(a4)\n\t"
        "lw   a4, 0(a4)\n\t"
        "j    1b\n\t"
        "2:\n\t"
        "ret\n\t"
    );
}
