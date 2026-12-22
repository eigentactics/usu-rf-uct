# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
# pt-arity controls, set ind: an indirect call through a pointer loaded from untracked memory may reach
# code outside the analysed set; the node passed to it escapes (indirect-ext). i_local calls an
# analysed function through its own address: no escape.
        .option nopic
        .macro ALLOC
        lui a5,%hi(g_osi_funcs_p)
        lw a5,%lo(g_osi_funcs_p)(a5)
        li a0,1008
        lw a5,372(a5)
        jalr a5
        .endm
        .section .text.i_local,"ax",@progbits
        .globl i_local
        .type i_local,@function
i_local:
        addi sp,sp,-16
        sw ra,12(sp)
        ALLOC
        lui a5,%hi(i_sink)
        addi a5,a5,%lo(i_sink)
        jalr a5
        lw ra,12(sp)
        addi sp,sp,16
        ret
        .size i_local, .-i_local
        .section .text.i_sink,"ax",@progbits
        .type i_sink,@function
i_sink:
        ret
        .size i_sink, .-i_sink
        .section .text.i_unknown,"ax",@progbits
        .globl i_unknown
        .type i_unknown,@function
i_unknown:                      # (*s0->fn)(node)
        addi sp,sp,-16
        sw ra,12(sp)
        sw s0,8(sp)
        mv s0,a0
        ALLOC
        lw a5,4(s0)
        jalr a5
        lw ra,12(sp)
        lw s0,8(sp)
        addi sp,sp,16
        ret
        .size i_unknown, .-i_unknown
