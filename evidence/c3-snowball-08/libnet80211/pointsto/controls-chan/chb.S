# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
# pt-channels controls, set b: escapes. c_event posts an event whose copied data holds a node
# (escape event-copy); c_unres calls through a pointer loaded from untracked memory with a node in a0
# (escape indirect-ext); c_outside stores a node into a global defined outside the analysed
# set (escape store-to-outside-global). c_retp and c_rets return a node to outside callers: c_retp is
# declared to return a pointer (escape return-to-outside), c_rets a scalar (no escape). c_nonzero
# stores a node through a .data pointer whose initial word is 5 (untracked: store-through-untracked).
        .option nopic
        .macro OSI slot
        lui t0,%hi(g_osi_funcs_p)
        lw t0,%lo(g_osi_funcs_p)(t0)
        lw t0,\slot(t0)
        jalr t0
        .endm
        .macro FN name
        .section .text.\name,"ax",@progbits
        .type \name,@function
\name:
        .endm
        .section .bss.g_unk,"aw",@nobits
g_unk:  .space 4

        .globl c_event
        FN c_event
        addi sp,sp,-32
        sw ra,28(sp)
        li a0,1008
        OSI 372
        sw a0,8(sp)
        li a0,0
        li a1,0
        addi a2,sp,8
        li a3,4
        li a4,0
        OSI 180
        lw ra,28(sp)
        addi sp,sp,32
        ret
        .size c_event, .-c_event

        .globl c_unres
        FN c_unres
        addi sp,sp,-16
        sw ra,12(sp)
        li a0,1008
        OSI 372
        lui t1,%hi(g_unk)
        lw t1,%lo(g_unk)(t1)
        jalr t1
        lw ra,12(sp)
        addi sp,sp,16
        ret
        .size c_unres, .-c_unres

        .globl c_outside
        FN c_outside
        addi sp,sp,-16
        sw ra,12(sp)
        li a0,1008
        OSI 372
        lui t1,%hi(idf_global)
        sw a0,%lo(idf_global)(t1)
        li a0,0
        lw ra,12(sp)
        addi sp,sp,16
        ret
        .size c_outside, .-c_outside

        .globl c_retp
        FN c_retp
        addi sp,sp,-16
        sw ra,12(sp)
        li a0,1008
        OSI 372
        lw ra,12(sp)
        addi sp,sp,16
        ret
        .size c_retp, .-c_retp

        .globl c_rets
        FN c_rets
        addi sp,sp,-16
        sw ra,12(sp)
        li a0,1008
        OSI 372
        lw ra,12(sp)
        addi sp,sp,16
        ret
        .size c_rets, .-c_rets

        .section .data.g_dptr_chb,"aw",@progbits
g_dptr_chb: .word 5
        .globl c_nonzero
        FN c_nonzero
        addi sp,sp,-16
        sw ra,12(sp)
        li a0,1008
        OSI 372
        lui t1,%hi(g_dptr_chb)
        lw t1,%lo(g_dptr_chb)(t1)
        sw a0,0(t1)
        li a0,0
        lw ra,12(sp)
        addi sp,sp,16
        ret
        .size c_nonzero, .-c_nonzero
