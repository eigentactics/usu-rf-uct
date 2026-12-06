/*
 * SPDX-FileCopyrightText: Espressif Systems (Shanghai) CO LTD
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 * Derived from Espressif ESP-IDF v6.1.1 (prebuilt radio libraries or linker scripts); modified. See NOTICE.
 */
#include <stdint.h>

extern void **r_modules_funcs_p;

/*
 * The pinned entry reads three slots at incoming sp+0, sp+4, and sp+8
 * in addition to a0-a7. A naked entry preserves that ABI despite the
 * eight-parameter declaration, and preserves the register state at the
 * final tail call.
 */
__attribute__((naked))
uint32_t r_rw_crypto_aes_ccm(void *arg0, uint32_t arg1, uint32_t arg2,
                            uint32_t arg3, uint32_t arg4, void *arg5,
                            uint32_t arg6, uint32_t arg7)
{
    __asm__(
        "addi sp, sp, -48\n\t"
        "sw s8, 8(sp)\n\t"
        "lui s8, %hi(r_modules_funcs_p)\n\t"
        "sw s2, 32(sp)\n\t"
        "mv s2, a5\n\t"
        "lw a5, %lo(r_modules_funcs_p)(s8)\n\t"
        "sw s1, 36(sp)\n\t"
        "sw s3, 28(sp)\n\t"
        "sw s4, 24(sp)\n\t"
        "mv s3, a4\n\t"
        "mv s4, a3\n\t"
        "lw a4, 796(a5)\n\t"
        "lw a3, 56(sp)\n\t"
        "mv s1, a1\n\t"
        "lw a1, 772(a5)\n\t"
        "sw s9, 4(sp)\n\t"
        "sw s10, 0(sp)\n\t"
        "lbu s9, 48(sp)\n\t"
        "lw s10, 52(sp)\n\t"
        "sw s0, 40(sp)\n\t"
        "sw s5, 20(sp)\n\t"
        "sw s6, 16(sp)\n\t"
        "sw s7, 12(sp)\n\t"
        "mv s5, a2\n\t"
        "mv s7, a0\n\t"
        "sw ra, 44(sp)\n\t"
        "li a2, 0\n\t"
        "li a0, 84\n\t"
        "mv s6, a7\n\t"
        "mv s0, a6\n\t"
        "jalr a4\n\t"

        "sw s10, 24(a0)\n\t"
        "sw s7, 28(a0)\n\t"
        "sw s6, 32(a0)\n\t"
        "sw s5, 36(a0)\n\t"
        "sw s4, 40(a0)\n\t"
        "sb s9, 79(a0)\n\t"
        "sh s3, 44(a0)\n\t"
        "sb s2, 80(a0)\n\t"
        "addi a4, a0, 49\n\t"
        "li a5, 12\n\t"
        "li a3, -1\n\t"
        "1:\n\t"
        "add a2, s1, a5\n\t"
        "lbu a2, 0(a2)\n\t"
        "addi a5, a5, -1\n\t"
        "addi a4, a4, 1\n\t"
        "sb a2, -1(a4)\n\t"
        "bne a5, a3, 1b\n\t"

        "lbu a6, 81(a0)\n\t"
        "lw a5, %lo(r_modules_funcs_p)(s8)\n\t"
        "andi a6, a6, -2\n\t"
        "or a6, a6, s0\n\t"
        "andi a6, a6, -13\n\t"
        "ori a6, a6, 18\n\t"
        "sb a6, 81(a0)\n\t"

        "lw s0, 40(sp)\n\t"
        "lw ra, 44(sp)\n\t"
        "lw s1, 36(sp)\n\t"
        "lw s2, 32(sp)\n\t"
        "lw s3, 28(sp)\n\t"
        "lw s4, 24(sp)\n\t"
        "lw s5, 20(sp)\n\t"
        "lw s6, 16(sp)\n\t"
        "lw s7, 12(sp)\n\t"
        "lw s8, 8(sp)\n\t"
        "lw s9, 4(sp)\n\t"
        "lw s10, 0(sp)\n\t"
        "lw a5, 768(a5)\n\t"
        "addi sp, sp, 48\n\t"
        "jr a5\n\t"
    );
}
