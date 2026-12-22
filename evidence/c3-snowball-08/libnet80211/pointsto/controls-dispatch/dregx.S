# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
# Registration-table control with an outside registration: the entry c_regx registers its argument (outside
# code's handler, X) at a census writer site. The dispatcher must then also call outside code.
        .option nopic
        .globl c_regx
        .section .text.c_regx,"ax",@progbits
        .type c_regx,@function
c_regx:
        lui t1,%hi(g_regp)
        lw t2,%lo(g_regp)(t1)
        sw a0,8(t2)
        ret
        .size c_regx, .-c_regx
