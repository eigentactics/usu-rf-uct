# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
# Table-void case for the dispatch controls: an entry stores its (unknown) argument into g_tab+4.
        .option nopic
        .globl c_bad
        .section .text.c_bad,"ax",@progbits
        .type c_bad,@function
c_bad:
        lui t1,%hi(g_tab)
        sw a0,%lo(g_tab+4)(t1)
        ret
        .size c_bad, .-c_bad

