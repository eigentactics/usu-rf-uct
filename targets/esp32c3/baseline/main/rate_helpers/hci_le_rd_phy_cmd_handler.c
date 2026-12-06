/*
 * SPDX-FileCopyrightText: Espressif Systems (Shanghai) CO LTD
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 * Derived from Espressif ESP-IDF v6.1.1 (prebuilt radio libraries or linker scripts); modified. See NOTICE.
 */
#include <stdint.h>

extern void **r_modules_funcs_p;
extern void **r_plf_funcs_p;
extern void **r_ip_funcs_p;
extern uint8_t llc_env[];

/* Preserve incoming a2 for the allocator call, even though the public
   prototype names only the arguments in a0 and a1. */
__attribute__((naked))
uint32_t hci_le_rd_phy_cmd_handler(void *link_id, void *command)
{
    __asm__ volatile (
        "lui   a5, %hi(r_modules_funcs_p)\n\t"
        "lw    a5, %lo(r_modules_funcs_p)(a5)\n\t"
        "addi  sp, sp, -16\n\t"
        "sw    s2, 0(sp)\n\t"
        "lw    a5, 200(a5)\n\t"
        "mv    s2, a1\n\t"
        "lhu   a1, 0(a1)\n\t"
        "sw    s1, 4(sp)\n\t"
        "mv    s1, a0\n\t"
        "li    a0, 0x1101\n\t"
        "li    a3, 6\n\t"
        "sw    ra, 12(sp)\n\t"
        "sw    s0, 8(sp)\n\t"
        "jalr  a5\n\t"

        "lui   a5, %hi(r_plf_funcs_p)\n\t"
        "lw    a5, %lo(r_plf_funcs_p)(a5)\n\t"
        "mv    s0, a0\n\t"
        "lw    a5, 56(a5)\n\t"
        "jalr  a5\n\t"

        "lbu   a5, 13(a0)\n\t"
        "li    a3, 12\n\t"
        "bgeu  s1, a5, 1f\n\t"
        "lui   a5, %hi(llc_env)\n\t"
        "slli  s1, s1, 2\n\t"
        "addi  a5, a5, %lo(llc_env)\n\t"
        "add   a5, a5, s1\n\t"
        "lw    a5, 0(a5)\n\t"
        "beqz  a5, 1f\n\t"
        "lbu   a4, 68(a5)\n\t"
        "li    a2, 3\n\t"
        "andi  a4, a4, 3\n\t"
        "beq   a4, a2, 1f\n\t"
        "lbu   a4, 29(a5)\n\t"
        "li    a3, 0\n\t"
        "sb    a4, 5(s0)\n\t"
        "lbu   a5, 28(a5)\n\t"
        "sb    a5, 4(s0)\n\t"

        "1:\n\t"
        "sb    a3, 0(s0)\n\t"
        "lhu   a5, 0(s2)\n\t"
        "mv    a0, s0\n\t"
        "sh    a5, 2(s0)\n\t"
        "lui   a5, %hi(r_ip_funcs_p)\n\t"
        "lw    a5, %lo(r_ip_funcs_p)(a5)\n\t"
        "lw    a5, 140(a5)\n\t"
        "jalr  a5\n\t"

        "lw    ra, 12(sp)\n\t"
        "lw    s0, 8(sp)\n\t"
        "lw    s1, 4(sp)\n\t"
        "lw    s2, 0(sp)\n\t"
        "li    a0, 0\n\t"
        "addi  sp, sp, 16\n\t"
        "ret\n\t"
    );
}
