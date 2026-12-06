/*
 * SPDX-FileCopyrightText: Espressif Systems (Shanghai) CO LTD
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 * Derived from Espressif ESP-IDF v6.1.1 (prebuilt radio libraries or linker scripts); modified. See NOTICE.
 */
#include <stdint.h>

extern void *vhci_env_p;
extern void **r_osi_funcs_p;

__attribute__((naked))
uint32_t r_vhci_flow_on(void)
{
    /* The null-environment path leaves the incoming a0 unchanged. */
    __asm__ volatile (
        "addi sp, sp, -32\n\t"
        "sw ra, 28(sp)\n\t"
        "sw s0, 24(sp)\n\t"
        "sw s1, 20(sp)\n\t"
        "lui s1, %hi(vhci_env_p)\n\t"
        "lw a5, %lo(vhci_env_p)(s1)\n\t"
        "beqz a5, 1f\n\t"

        "lui s0, %hi(r_osi_funcs_p)\n\t"
        "lw a5, %lo(r_osi_funcs_p)(s0)\n\t"
        "lw a5, 108(a5)\n\t"
        "jalr ra, 0(a5)\n\t"
        "beqz a0, 2f\n\t"

        "lw a4, %lo(vhci_env_p)(s1)\n\t"
        "lw a5, %lo(r_osi_funcs_p)(s0)\n\t"
        "sw zero, 12(sp)\n\t"
        "lw a0, 4(a4)\n\t"
        "lw a5, 48(a5)\n\t"
        "addi a1, sp, 12\n\t"
        "jalr ra, 0(a5)\n\t"
        "li a5, 1\n\t"
        "bne a0, a5, 1f\n\t"
        "lw a5, 12(sp)\n\t"
        "beqz a5, 1f\n\t"
        "lw a5, %lo(r_osi_funcs_p)(s0)\n\t"
        "lw a5, 32(a5)\n\t"
        "jalr ra, 0(a5)\n\t"

        "1:\n\t"
        "lw ra, 28(sp)\n\t"
        "lw s0, 24(sp)\n\t"
        "lw s1, 20(sp)\n\t"
        "addi sp, sp, 32\n\t"
        "ret\n\t"

        "2:\n\t"
        "lw a4, %lo(vhci_env_p)(s1)\n\t"
        "lw a5, %lo(r_osi_funcs_p)(s0)\n\t"
        "lw s0, 24(sp)\n\t"
        "lw ra, 28(sp)\n\t"
        "lw s1, 20(sp)\n\t"
        "lw a5, 56(a5)\n\t"
        "lw a0, 4(a4)\n\t"
        "addi sp, sp, 32\n\t"
        "jr a5\n\t"
    );
}
