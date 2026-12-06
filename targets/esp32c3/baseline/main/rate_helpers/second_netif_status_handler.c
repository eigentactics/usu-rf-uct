/*
 * SPDX-FileCopyrightText: Espressif Systems (Shanghai) CO LTD
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 * Derived from Espressif ESP-IDF v6.1.1 (prebuilt radio libraries or linker scripts); modified. See NOTICE.
 */
#include <stdint.h>

extern uint8_t s_netif[];
extern uint8_t s_netif_ra_enabled[];
extern void second_netif_ra_send(void *);
extern void sys_untimeout(void (*)(void *), void *);

/*
 * The already-enabled path returns the incoming a0 unchanged, even though
 * the C prototype has no arguments. Use a naked body to preserve that
 * register behavior as well as the tail call's return value.
 */
__attribute__((naked))
uint32_t second_netif_status_handler(void)
{
    __asm__ volatile (
        "lui t0, %hi(s_netif)\n"
        "lw t0, %lo(s_netif)(t0)\n"
        "lbu t0, 527(t0)\n"
        "andi t0, t0, 1\n"
        "beqz t0, 1f\n"

        "lui t0, %hi(s_netif_ra_enabled)\n"
        "lbu t0, %lo(s_netif_ra_enabled)(t0)\n"
        "bnez t0, 3f\n"
        "li a0, 0\n"
        "tail notify_lwip_send_ra\n"

        "1:\n"
        "addi sp, sp, -16\n"
        "sw ra, 12(sp)\n"
        "sw s0, 8(sp)\n"
        "li s0, 0\n"
        "2:\n"
        "lui a0, %hi(second_netif_ra_send)\n"
        "addi a0, a0, %lo(second_netif_ra_send)\n"
        "mv a1, s0\n"
        "call sys_untimeout\n"
        "addi s0, s0, 1\n"
        "li t0, 5\n"
        "bne s0, t0, 2b\n"

        "lui a0, %hi(second_netif_ra_send)\n"
        "addi a0, a0, %lo(second_netif_ra_send)\n"
        "lui t0, %hi(s_netif_ra_enabled)\n"
        "sb zero, %lo(s_netif_ra_enabled)(t0)\n"
        "lw s0, 8(sp)\n"
        "lw ra, 12(sp)\n"
        "addi sp, sp, 16\n"
        "3:\n"
        "ret\n"
    );
}
