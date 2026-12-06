/*
 * SPDX-FileCopyrightText: Espressif Systems (Shanghai) CO LTD
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 * Derived from Espressif ESP-IDF v6.1.1 (prebuilt radio libraries or linker scripts); modified. See NOTICE.
 */
#include <stdint.h>

uint32_t r_lld_adv_dynamic_pti_process(void *);

/*
 * The extended path forwards the incoming a1 and a2 even though the
 * published prototype names only a0. Keep the dispatch at the ABI level.
 */
__asm__(
    ".pushsection .rodata.r_lld_adv_dynamic_pti_process,\"a\",@progbits\n"
    ".Ladv_pti_file:\n"
    "    .asciz \"lld_adv.c\"\n"
    ".popsection\n"

    ".pushsection .text.r_lld_adv_dynamic_pti_process,\"ax\",@progbits\n"
    ".balign 2\n"
    ".globl r_lld_adv_dynamic_pti_process\n"
    ".type r_lld_adv_dynamic_pti_process, @function\n"
    "r_lld_adv_dynamic_pti_process:\n"
    "    beqz a0, .Ladv_pti_null\n"
    "    lui a5, %hi(r_modules_funcs_p)\n"
    "    lw a4, %lo(r_modules_funcs_p)(a5)\n"
    "    lhu a5, 116(a0)\n"
    "    addi sp, sp, -32\n"
    "    sw ra, 28(sp)\n"
    "    sw s0, 24(sp)\n"
    "    sw s1, 20(sp)\n"
    "    sw s2, 16(sp)\n"
    "    sw s3, 12(sp)\n"
    "    andi a5, a5, 16\n"
    "    mv s0, a0\n"
    "    beqz a5, .Ladv_pti_extended\n"

    "    lw a5, 404(a4)\n"
    "    jalr a5\n"
    "    beqz a0, .Ladv_pti_return\n"
    "    lui a5, %hi(r_ip_funcs_p)\n"
    "    lw a5, %lo(r_ip_funcs_p)(a5)\n"
    "    mv a0, s0\n"
    "    lw a5, 1880(a5)\n"
    "    j .Ladv_pti_tail\n"

    ".Ladv_pti_extended:\n"
    "    lw a5, 396(a4)\n"
    "    mv s1, a1\n"
    "    mv s2, a2\n"
    "    jalr a5\n"
    "    beqz a0, .Ladv_pti_return\n"
    "    lui s3, %hi(r_plf_funcs_p)\n"
    "    lw a5, %lo(r_plf_funcs_p)(s3)\n"
    "    lw a5, 240(a5)\n"
    "    jalr a5\n"
    "    lbu a5, 24(a0)\n"
    "    bnez a5, .Ladv_pti_extended_dispatch\n"

    "    lw a5, %lo(r_plf_funcs_p)(s3)\n"
    "    lw a5, 8(a5)\n"
    "    lui a1, %hi(.Ladv_pti_file)\n"
    "    li a2, 1173\n"
    "    addi a1, a1, %lo(.Ladv_pti_file)\n"
    "    li a0, 0\n"
    "    j .Ladv_pti_tail\n"

    ".Ladv_pti_extended_dispatch:\n"
    "    lui a5, %hi(r_ip_funcs_p)\n"
    "    lw a5, %lo(r_ip_funcs_p)(a5)\n"
    "    mv a0, s0\n"
    "    lw a5, 1892(a5)\n"
    "    mv a2, s2\n"
    "    mv a1, s1\n"

    ".Ladv_pti_tail:\n"
    "    lw ra, 28(sp)\n"
    "    lw s0, 24(sp)\n"
    "    lw s1, 20(sp)\n"
    "    lw s2, 16(sp)\n"
    "    lw s3, 12(sp)\n"
    "    addi sp, sp, 32\n"
    "    jr a5\n"

    ".Ladv_pti_return:\n"
    "    lw ra, 28(sp)\n"
    "    lw s0, 24(sp)\n"
    "    lw s1, 20(sp)\n"
    "    lw s2, 16(sp)\n"
    "    lw s3, 12(sp)\n"
    "    addi sp, sp, 32\n"
    ".Ladv_pti_null:\n"
    "    ret\n"
    ".size r_lld_adv_dynamic_pti_process, .-r_lld_adv_dynamic_pti_process\n"
    ".popsection\n"
);
