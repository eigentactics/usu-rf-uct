/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint8_t s_second_netif[];

/* Preserve a0 as-is on the null path and as left by the callee otherwise. */
__attribute__((naked))
uint32_t esp_openthread_border_router_second_netif_deinit(void)
{
    __asm__ volatile (
        "addi sp, sp, -16\n\t"
        "sw s0, 8(sp)\n\t"
        "lui s0, %hi(s_second_netif)\n\t"
        "lw a5, %lo(s_second_netif)(s0)\n\t"
        "sw ra, 12(sp)\n\t"
        "beqz a5, 1f\n\t"
        "call esp_openthread_second_netif_nd6_deinit\n\t"
        "sw zero, %lo(s_second_netif)(s0)\n\t"
        "1:\n\t"
        "lw ra, 12(sp)\n\t"
        "lw s0, 8(sp)\n\t"
        "addi sp, sp, 16\n\t"
        "ret\n\t"
    );
}
