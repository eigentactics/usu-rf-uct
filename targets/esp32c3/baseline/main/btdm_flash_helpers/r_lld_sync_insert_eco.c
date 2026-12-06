/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
/* Preserve the tail-call ABI without assuming a prototype for r_lld_sync_insert. */
__asm__(
    ".pushsection .text.r_lld_sync_insert_eco,\"ax\",@progbits\n"
    ".p2align 1\n"
    ".globl r_lld_sync_insert_eco\n"
    ".type r_lld_sync_insert_eco, @function\n"
    "r_lld_sync_insert_eco:\n"
    "    lui   a5, %hi(lld_sync_env)\n"
    "    slli  a6, a0, 2\n"
    "    addi  a5, a5, %lo(lld_sync_env)\n"
    "    add   a5, a5, a6\n"
    "    lw    a5, 0(a5)\n"
    "    li    a6, 2500\n"
    "    sw    a6, 16(a5)\n"
    "    lbu   a6, 87(a5)\n"
    "    bnez  a6, 1f\n"
    "    li    a6, 31\n"
    "    sb    a6, 22(a5)\n"
    "1:\n"
    "    tail  r_lld_sync_insert\n"
    ".size r_lld_sync_insert_eco, .-r_lld_sync_insert_eco\n"
    ".popsection\n"
);
