/*
 * SPDX-FileCopyrightText: Espressif Systems (Shanghai) CO LTD
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 * Derived from Espressif ESP-IDF v6.1.1 (prebuilt radio libraries or linker scripts); modified. See NOTICE.
 */
#include <stdint.h>
#include "phy/phy_funcs.h"

/*
 * Preserve the RV32 stack layout: the halfword lookup is unchecked.
 * In particular, a gain of 0x7f reads sp+78, the upper half of the
 * incoming s7 saved at sp+76, rather than a member of the six-entry table.
 */
__attribute__((naked))
uint32_t gen_rx_gain_table(uint32_t, uint32_t, uint32_t, uint32_t,
                           uint32_t, uint32_t, uint32_t);

__attribute__((naked))
uint32_t gen_rx_gain_table(uint32_t out, uint32_t limit, uint32_t codes,
                           uint32_t deltas, uint32_t gains, uint32_t count,
                           uint32_t debug)
{
    __asm__ volatile (
        "addi sp, sp, -112\n"
        "sw s6, 80(sp)\n"
        "mv s6, a5\n"
        "lui a5, 0x10\n"
        "sw a5, 36(sp)\n"
        "lui a5, 0xd0\n"
        "sw s0, 104(sp)\n"
        "sw s2, 96(sp)\n"
        "sw s4, 88(sp)\n"
        "sw s5, 84(sp)\n"
        "sw s7, 76(sp)\n"
        "sw s8, 72(sp)\n"
        "sw s9, 68(sp)\n"
        "sw s10, 64(sp)\n"
        "sw s11, 60(sp)\n"
        "addi a5, a5, 5\n"
        "sw ra, 108(sp)\n"
        "sw s1, 100(sp)\n"
        "sw s3, 92(sp)\n"
        "sw a5, 40(sp)\n"
        "lbu s1, 0(a4)\n"
        "lui a5, 0x1f0\n"
        "addi a5, a5, 29\n"
        "mv s11, a0\n"
        "mv t1, a1\n"
        "mv t3, a2\n"
        "mv s4, a3\n"
        "mv s5, a4\n"
        "mv s7, a6\n"
        "sw a5, 44(sp)\n"
        "li s2, 0\n"
        "li s0, 0\n"
        "addi s9, s6, -1\n"
        "li s8, 6\n"
        "lui t4, %hi(.Lgrgt_entry_fmt)\n"
        "li s10, 127\n"

        ".Lgrgt_loop:\n"
        "add a5, s4, s0\n"
        "add a4, s5, s0\n"
        "lb a5, 0(a5)\n"
        "lb a4, 0(a4)\n"
        "slli a3, s2, 24\n"
        "andi s3, s2, 255\n"
        "add a5, a5, a4\n"
        "srai a3, a3, 24\n"
        "bne s1, a5, .Lgrgt_pack\n"
        "bge s0, s9, .Lgrgt_pack\n"

        ".Lgrgt_advance:\n"
        "addi s0, s0, 1\n"
        "andi s0, s0, 255\n"
        "add a5, s4, s0\n"
        "lb a5, 0(a5)\n"
        "bnez a5, .Lgrgt_load_gain\n"
        "blt s0, s9, .Lgrgt_advance\n"

        ".Lgrgt_load_gain:\n"
        "add a5, s5, s0\n"
        "lbu s1, 0(a5)\n"

        ".Lgrgt_pack:\n"
        "div a4, s1, s8\n"
        "addi a2, sp, 48\n"
        "add a1, t3, s0\n"
        "srai a3, a3, 1\n"
        "slli a3, a3, 2\n"
        "add a3, a3, s11\n"
        "rem a5, s1, s8\n"
        "slli a4, a4, 1\n"
        "add a4, a4, a2\n"
        "lhu a4, -12(a4)\n"
        "lbu a2, 0(a1)\n"
        "slli a4, a4, 3\n"
        "slli a4, a4, 16\n"
        "srli a4, a4, 16\n"
        "slli a2, a2, 8\n"
        "add a0, a4, a5\n"
        "add a2, a2, a0\n"
        "slli a2, a2, 16\n"
        "andi a0, s3, 1\n"
        "srli a2, a2, 16\n"
        "beqz a0, .Lgrgt_store_low\n"
        "lw a6, 0(a3)\n"
        "slli a0, a2, 16\n"
        "add a0, a0, a6\n"
        "sw a0, 0(a3)\n"

        ".Lgrgt_log_entry:\n"
        "beqz s7, .Lgrgt_check_limit\n"
        "add a3, s4, s0\n"
        "lb a3, 0(a3)\n"
        "addi a0, t4, %lo(.Lgrgt_entry_fmt)\n"
        "mv a7, s0\n"
        "sw a3, 0(sp)\n"
        "lbu a3, 0(a1)\n"
        "mv a6, s6\n"
        "mv a1, s2\n"
        "sw t3, 28(sp)\n"
        "sw t1, 24(sp)\n"
        "call phy_printf\n"
        "lw t3, 28(sp)\n"
        "lw t1, 24(sp)\n"
        "lui t4, %hi(.Lgrgt_entry_fmt)\n"

        ".Lgrgt_check_limit:\n"
        "bgeu t1, s1, .Lgrgt_next\n"
        "beqz s7, .Lgrgt_return\n"
        "lui a0, %hi(.Lgrgt_max_fmt)\n"
        "mv a1, s2\n"
        "addi a0, a0, %lo(.Lgrgt_max_fmt)\n"
        "call phy_printf\n"

        ".Lgrgt_return:\n"
        "lw ra, 108(sp)\n"
        "lw s0, 104(sp)\n"
        "mv a0, s3\n"
        "lw s1, 100(sp)\n"
        "lw s2, 96(sp)\n"
        "lw s3, 92(sp)\n"
        "lw s4, 88(sp)\n"
        "lw s5, 84(sp)\n"
        "lw s6, 80(sp)\n"
        "lw s7, 76(sp)\n"
        "lw s8, 72(sp)\n"
        "lw s9, 68(sp)\n"
        "lw s10, 64(sp)\n"
        "lw s11, 60(sp)\n"
        "addi sp, sp, 112\n"
        "ret\n"

        ".Lgrgt_store_low:\n"
        "sw a2, 0(a3)\n"
        "j .Lgrgt_log_entry\n"

        ".Lgrgt_next:\n"
        "addi s1, s1, 1\n"
        "addi s2, s2, 1\n"
        "andi s1, s1, 255\n"
        "bne s2, s10, .Lgrgt_loop\n"
        "li s3, 85\n"
        "j .Lgrgt_return\n"

        ".pushsection .rodata.gen_rx_gain_table.str1.4,\"aMS\",@progbits,1\n"
        ".balign 4\n"
        ".Lgrgt_entry_fmt:\n"
        ".asciz \"index: %d value: 0x%x 0x%x 0x%x %d %d %d %d\\n\"\n"
        ".balign 4\n"
        ".Lgrgt_max_fmt:\n"
        ".asciz \"max_gain: %d\\n\"\n"
        ".popsection\n"
    );
}
