/*
 * SPDX-FileCopyrightText: Espressif Systems (Shanghai) CO LTD
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 * Derived from Espressif ESP-IDF v6.1.1 (prebuilt radio libraries or linker scripts); modified. See NOTICE.
 */
#include <stdint.h>
#include "btdm/placement.h"

extern uint32_t p_lld_cca;
extern void **r_ip_funcs_p;

/*
 * The mode-3 path stores the entry value of a2, even though the C
 * prototype names only two arguments. Keep the body in assembly so
 * that value and the indirect call's register state are preserved.
 */
__attribute__((naked, section(C3_BTDM_SECTION(".iram1.23", ".text.r_lld_cca_data_handle_lbt"))))
uint32_t r_lld_cca_data_handle_lbt(uint32_t sample __attribute__((unused)),
                                  uint32_t index __attribute__((unused)))
{
    __asm__ volatile (
        "lui  a5, %hi(p_lld_cca)\n\t"
        "lw   a4, %lo(p_lld_cca)(a5)\n\t"
        "li   a5, 12\n\t"
        "mul  a1, a1, a5\n\t"
        "addi sp, sp, -16\n\t"
        "sw   s0, 8(sp)\n\t"
        "lw   s0, 40(a4)\n\t"
        "sw   ra, 12(sp)\n\t"
        "add  s0, s0, a1\n\t"

        "lbu  a5, 0(s0)\n\t"
        "andi a3, a5, 8\n\t"
        "bnez a3, 9f\n\t"
        "sb   a0, 1(s0)\n\t"
        "andi a3, a5, 64\n\t"
        "beqz a3, 3f\n\t"

        "lb   a3, 7(a4)\n\t"
        "blt  a3, a0, 1f\n\t"
        "lui  a5, %hi(r_ip_funcs_p)\n\t"
        "lw   a5, %lo(r_ip_funcs_p)(a5)\n\t"
        "lui  a4, 1\n\t"
        "li   a0, 0\n\t"
        "add  a5, a5, a4\n\t"
        "lw   a5, -1668(a5)\n\t"
        "jalr ra, 0(a5)\n\t"
        "j    2f\n\t"

        "1:\n\t"
        "ori  a3, a5, 8\n\t"
        "sb   a3, 0(s0)\n\t"
        "lhu  a4, 4(a4)\n\t"
        "li   a3, 2\n\t"
        "srai a4, a4, 8\n\t"
        "andi a4, a4, 15\n\t"
        "bne  a4, a3, 2f\n\t"
        "ori  a5, a5, -120\n\t"
        "sb   a5, 0(s0)\n\t"

        "2:\n\t"
        "lbu  a5, 0(s0)\n\t"
        "andi a5, a5, -65\n\t"
        "j    8f\n\t"

        "3:\n\t"
        "lhu  a3, 4(a4)\n\t"
        "li   a1, 3\n\t"
        "srli a3, a3, 12\n\t"
        "bne  a3, a1, 5f\n\t"
        "lb   a4, 7(a4)\n\t"
        "blt  a4, a0, 4f\n\t"
        "sw   a2, 4(s0)\n\t"
        "j    9f\n\t"

        "4:\n\t"
        "ori  a5, a5, 10\n\t"
        "j    8f\n\t"

        "5:\n\t"
        "li   a2, 4\n\t"
        "bne  a3, a2, 9f\n\t"
        "lb   a4, 7(a4)\n\t"
        "andi a5, a5, -3\n\t"
        "slt  a4, a4, a0\n\t"
        "slli a4, a4, 1\n\t"
        "or   a5, a5, a4\n\t"

        "8:\n\t"
        "sb   a5, 0(s0)\n\t"

        "9:\n\t"
        "lw   ra, 12(sp)\n\t"
        "lw   s0, 8(sp)\n\t"
        "addi sp, sp, 16\n\t"
        "ret\n\t"
    );
}
