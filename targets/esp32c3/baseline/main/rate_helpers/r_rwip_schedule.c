/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint8_t rwip_env[];
extern void **r_modules_funcs_p;

__attribute__((naked))
uint32_t r_rwip_schedule(void)
{
    /* The early return leaves the incoming value of a0 unchanged. */
    __asm__(
        "lui  a5, %hi(rwip_env+22)\n\t"
        "lhu  a5, %lo(rwip_env+22)(a5)\n\t"
        "andi a5, a5, 1\n\t"
        "bnez a5, 1f\n\t"
        "lui  a5, %hi(r_modules_funcs_p)\n\t"
        "lw   a5, %lo(r_modules_funcs_p)(a5)\n\t"
        "lw   a5, 260(a5)\n\t"
        "jr   a5\n"
        "1:\n\t"
        "ret\n\t"
    );
}
