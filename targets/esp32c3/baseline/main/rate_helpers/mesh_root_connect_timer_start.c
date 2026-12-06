/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint8_t g_is_standalone_sta;
extern uint8_t root_connect_timer[20];
extern void **g_osi_funcs_p;

/* The standalone path returns with the incoming a0 unchanged. */
__attribute__((naked))
uint32_t mesh_root_connect_timer_start(void)
{
    __asm__(
        "lui a5, %hi(g_is_standalone_sta)\n\t"
        "lbu a5, %lo(g_is_standalone_sta)(a5)\n\t"
        "bnez a5, 1f\n\t"
        "lui a5, %hi(g_osi_funcs_p)\n\t"
        "lw a5, %lo(g_osi_funcs_p)(a5)\n\t"
        "lui a0, %hi(root_connect_timer)\n\t"
        "li a2, 0\n\t"
        "lw a5, 224(a5)\n\t"
        "li a1, 1000\n\t"
        "addi a0, a0, %lo(root_connect_timer)\n\t"
        "jr a5\n"
        "1:\n\t"
        "ret\n\t"
    );
}
