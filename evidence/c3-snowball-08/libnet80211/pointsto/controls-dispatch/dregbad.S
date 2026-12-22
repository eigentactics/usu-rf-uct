# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
# Registration-table void case: an entry stores r2 into the table at a site that is not a census writer.
        .option nopic
        .globl c_regbad
        .section .text.c_regbad,"ax",@progbits
        .type c_regbad,@function
c_regbad:
        lui t1,%hi(g_regp)
        lw a0,%lo(g_regp)(t1)
        lui t1,%hi(r2)
        addi t1,t1,%lo(r2)
        sw t1,8(a0)
        ret
        .size c_regbad, .-c_regbad
        .section .text.r2,"ax",@progbits
        .type r2,@function
r2:     ret
        .size r2, .-r2
