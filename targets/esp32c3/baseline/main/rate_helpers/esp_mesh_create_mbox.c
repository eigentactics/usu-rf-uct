/*
 * SPDX-FileCopyrightText: Espressif Systems (Shanghai) CO LTD
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 * Derived from Espressif ESP-IDF v6.1.1 (prebuilt radio libraries or linker scripts); modified. See NOTICE.
 */
#include <stdint.h>

extern uint32_t g_log_level;
extern void **g_osi_funcs_p;

static const char mbox_log_strings[] __attribute__((used, aligned(4))) =
    "mesh_utilities.c\0\0\0\0"
    "mesh\0\0\0\0"
    "I (%d) %s: %s %u null args\n";

/* The binary forwards incoming a1 and a2 to queue creation even though
 * the supplied C prototype names only a0. Preserve those registers at entry. */
__attribute__((naked))
uint32_t esp_mesh_create_mbox(uint32_t mbox __attribute__((unused)))
{
    __asm__ volatile (
        "addi sp, sp, -16\n"
        "sw s0, 8(sp)\n"
        "sw ra, 12(sp)\n"
        "sw s1, 4(sp)\n"
        "mv s0, a0\n"
        "bnez a0, 2f\n"

        "lla a5, g_log_level\n"
        "lw a4, 0(a5)\n"
        "li a5, 2\n"
        "bgeu a5, a4, 1f\n"
        "lla a5, g_osi_funcs_p\n"
        "lw a5, 0(a5)\n"
        "li s0, 0x4008\n"
        "mv a0, s0\n"
        "beqz a5, 5f\n"
        "lw s1, 332(a5)\n"
        "beqz s1, 5f\n"
        "lw a5, 340(a5)\n"
        "jalr ra, 0(a5)\n"
        "mv a3, a0\n"
        "lla a5, mbox_log_strings\n"
        "addi a1, a5, 20\n"
        "addi a2, a5, 28\n"
        "mv a4, a1\n"
        "li a0, 3\n"
        "li a6, 98\n"
        "jalr ra, 0(s1)\n"
        "mv a0, s0\n"
        "j 5f\n"

        "1:\n"
        "li a0, 0x4008\n"
        "j 5f\n"

        "2:\n"
        "lla s1, g_osi_funcs_p\n"
        "lw a5, 0(s1)\n"
        "mv a0, a1\n"
        "mv a1, a2\n"
        "lw a5, 92(a5)\n"
        "jalr ra, 0(a5)\n"
        "mv a5, a0\n"
        "sw a0, 0(s0)\n"
        "li a0, -1\n"
        "beqz a5, 5f\n"
        "lbu a5, 8(s0)\n"
        "andi a5, a5, 1\n"
        "beqz a5, 4f\n"

        "lw a5, 0(s1)\n"
        "lw a5, 72(a5)\n"
        "jalr ra, 0(a5)\n"
        "sw a0, 4(s0)\n"
        "bnez a0, 4f\n"
        "lw a5, 0(s1)\n"
        "lw a0, 0(s0)\n"
        "lw a5, 96(a5)\n"
        "jalr ra, 0(a5)\n"
        "li a0, -1\n"
        "sw zero, 0(s0)\n"
        "j 5f\n"

        "4:\n"
        "li a0, 0\n"

        "5:\n"
        "lw ra, 12(sp)\n"
        "lw s0, 8(sp)\n"
        "lw s1, 4(sp)\n"
        "addi sp, sp, 16\n"
        "ret\n"
    );
}
