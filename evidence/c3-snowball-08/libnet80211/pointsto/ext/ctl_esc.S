# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
# pt-arity controls, set esc: each function is run alone (--extern-entry is not needed: all are global)
# and must make the node escape under the reason named in run.sh.
        .option nopic
        .macro ALLOC
        lui a5,%hi(g_osi_funcs_p)
        lw a5,%lo(g_osi_funcs_p)(a5)
        li a0,1008
        lw a5,372(a5)
        jalr a5
        .endm
        .section .text.e_keep,"ax",@progbits
        .globl e_keep
        .type e_keep,@function
e_keep:                         # ext_keep(0, node): retains its a1
        addi sp,sp,-16
        sw ra,12(sp)
        ALLOC
        mv a1,a0
        li a0,0
        call ext_keep
        lw ra,12(sp)
        addi sp,sp,16
        ret
        .size e_keep, .-e_keep
