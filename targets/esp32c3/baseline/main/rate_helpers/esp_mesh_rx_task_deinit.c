/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint8_t is_rx_running;
extern uint8_t mesh_rx_mbox[12];
extern void **g_osi_funcs_p;

/* The inactive path leaves the incoming a0 unchanged. A naked function
   preserves that behavior despite the no-argument C prototype. */
__attribute__((naked))
uint32_t esp_mesh_rx_task_deinit(void)
{
    __asm__ volatile (
        "lui   a5, %hi(is_rx_running)\n\t"
        "addi  a5, a5, %lo(is_rx_running)\n\t"
        "lbu   a4, 0(a5)\n\t"
        "addi  sp, sp, -32\n\t"
        "sw    ra, 28(sp)\n\t"
        "sw    zero, 12(sp)\n\t"
        "beqz  a4, 1f\n\t"
        "li    a0, 0\n\t"
        "sb    zero, 0(a5)\n\t"
        "call  esp_wifi_mesh_reg_rxcb\n\t"
        "lui   a5, %hi(mesh_rx_mbox)\n\t"
        "lw    a0, %lo(mesh_rx_mbox)(a5)\n\t"
        "beqz  a0, 1f\n\t"
        "lui   a5, %hi(g_osi_funcs_p)\n\t"
        "lw    a5, %lo(g_osi_funcs_p)(a5)\n\t"
        "li    a2, -1\n\t"
        "addi  a1, sp, 12\n\t"
        "lw    a5, 108(a5)\n\t"
        "jalr  ra, 0(a5)\n\t"
        "1:\n\t"
        "lw    ra, 28(sp)\n\t"
        "addi  sp, sp, 32\n\t"
        "ret\n\t"
    );
}
