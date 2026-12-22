# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
# pt-channels controls, set a. Node objects: g_osi_funcs_p slot 372 (_wifi_zalloc) with a0 = 1008.
# c_post sends a node on queue g_q, arms a timer with it and calls it through g_cb. The consumers
# that must be reported are c_handler (task_main's dispatch), c_rogue (a second receiver on g_q,
# the "unexpected consumer"), t_cb (timer) and r_cb (g_cb). c_other_q receives on g_q2, which carries
# no node, and r_other is only stored in g_cb2, which nothing calls: neither may be reported. c_zero
# stores a node through a never-stored .data pointer whose initial word is 0 (NULL: no escape).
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
        .section .bss.g_q,"aw",@nobits
g_q:    .space 4
        .section .bss.g_q2,"aw",@nobits
g_q2:   .space 4
        .section .bss.g_cb,"aw",@nobits
g_cb:   .space 4
        .section .bss.g_cb2,"aw",@nobits
g_cb2:  .space 4
        .section .bss.g_timer,"aw",@nobits
g_timer: .space 20
        .section .bss.g_unk,"aw",@nobits
g_unk:  .space 4

        .globl c_init
        FN c_init
        addi sp,sp,-16
        sw ra,12(sp)
        li a0,4
        li a1,8
        OSI 92
        lui t1,%hi(g_q)
        sw a0,%lo(g_q)(t1)
        li a0,4
        li a1,8
        OSI 92
        lui t1,%hi(g_q2)
        sw a0,%lo(g_q2)(t1)
        lui t1,%hi(r_cb)
        addi t1,t1,%lo(r_cb)
        lui t2,%hi(g_cb)
        sw t1,%lo(g_cb)(t2)
        lui t1,%hi(r_other)
        addi t1,t1,%lo(r_other)
        lui t2,%hi(g_cb2)
        sw t1,%lo(g_cb2)(t2)
        lui a0,%hi(task_main)
        addi a0,a0,%lo(task_main)
        li a3,0
        OSI 148
        lw ra,12(sp)
        addi sp,sp,16
        ret
        .size c_init, .-c_init

        .globl c_post
        FN c_post
        addi sp,sp,-32
        sw ra,28(sp)
        sw s0,24(sp)
        li a0,1008
        OSI 372
        mv s0,a0
        sw zero,8(sp)
        sw s0,12(sp)
        lui t1,%hi(g_q)
        lw a0,%lo(g_q)(t1)
        addi a1,sp,8
        li a2,-1
        OSI 100
        lui a0,%hi(g_timer)
        addi a0,a0,%lo(g_timer)
        lui a1,%hi(t_cb)
        addi a1,a1,%lo(t_cb)
        mv a2,s0
        OSI 236
        lui t1,%hi(g_cb)
        lw t1,%lo(g_cb)(t1)
        mv a0,s0
        jalr t1
        call h_shared
        li a0,0
        lw s0,24(sp)
        lw ra,28(sp)
        addi sp,sp,32
        ret
        .size c_post, .-c_post

        FN task_main
        addi sp,sp,-32
        sw ra,28(sp)
1:      lui t1,%hi(g_q)
        lw a0,%lo(g_q)(t1)
        addi a1,sp,8
        li a2,-1
        OSI 116
        lw a0,12(sp)
        call c_handler
        call h_only
        call h_shared
        j 1b
        .size task_main, .-task_main

        FN c_handler
        sw zero,0(a0)
        li a0,0
        ret
        .size c_handler, .-c_handler

        FN h_only
        ret
        .size h_only, .-h_only

        FN h_shared
        ret
        .size h_shared, .-h_shared

        .globl c_rogue
        FN c_rogue
        addi sp,sp,-32
        sw ra,28(sp)
        lui t1,%hi(g_q)
        lw a0,%lo(g_q)(t1)
        addi a1,sp,8
        li a2,-1
        OSI 116
        lw a0,12(sp)
        sw zero,0(a0)
        li a0,0
        lw ra,28(sp)
        addi sp,sp,32
        ret
        .size c_rogue, .-c_rogue

        .globl c_other_q
        FN c_other_q
        addi sp,sp,-32
        sw ra,28(sp)
        lui t1,%hi(g_q2)
        lw a0,%lo(g_q2)(t1)
        addi a1,sp,8
        li a2,-1
        OSI 116
        lw a0,12(sp)
        sw zero,0(a0)
        li a0,0
        lw ra,28(sp)
        addi sp,sp,32
        ret
        .size c_other_q, .-c_other_q

        FN t_cb
        sw zero,0(a0)
        li a0,0
        ret
        .size t_cb, .-t_cb

        FN r_cb
        sw zero,0(a0)
        li a0,0
        ret
        .size r_cb, .-r_cb

        FN r_other
        sw zero,0(a0)
        li a0,0
        ret
        .size r_other, .-r_other


        .section .data.g_dptr_ch,"aw",@progbits
g_dptr_ch: .word 0
        .globl c_zero
        FN c_zero
        addi sp,sp,-16
        sw ra,12(sp)
        li a0,1008
        OSI 372
        lui t1,%hi(g_dptr_ch)
        lw t1,%lo(g_dptr_ch)(t1)
        sw a0,0(t1)
        li a0,0
        lw ra,12(sp)
        addi sp,sp,16
        ret
        .size c_zero, .-c_zero
