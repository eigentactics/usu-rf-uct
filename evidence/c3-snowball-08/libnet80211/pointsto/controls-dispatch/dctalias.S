# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
# ctx-fix "closed" control: c_alias (entry) stores the address of a string into g_ta+0, an exact-offset non-function
# atom. A named table voids on it; a "closed" table reports it (REGALIAS) and stays applied.
        .option nopic
        .section .rodata.str_alias,"a",@progbits
str_alias: .asciz "x"
        .globl c_alias
        .section .text.c_alias,"ax",@progbits
        .type c_alias,@function
c_alias:
        lui t1,%hi(g_ta)
        lui t2,%hi(str_alias)
        addi t2,t2,%lo(str_alias)
        sw t2,%lo(g_ta)(t1)
        ret
        .size c_alias, .-c_alias
