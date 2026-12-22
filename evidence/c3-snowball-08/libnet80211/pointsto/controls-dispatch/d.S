# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
# n80-proofs2 dispatch and guard controls. task_main (created by c_init) receives messages from g_q and
#   - calls d_msg(msg): msg->fn(msg), the dispatcher site d_msg+0x4 (census mode);
#   - calls d_tab(msg): g_tab[msg->id].fn(msg), the dispatcher site d_tab+0xe (table mode).
# c_post posts a message with fn = h1; c_postx forwards a message it was given (outside code's message: X).
# h2 is a handler only outside posters use (in the census, never stored by analysed code).
# g_tab is an initialised table {t1, t2}; dbad.S's c_bad (entry) stores its argument into g_tab+4 (table-void case).
# c_g calls wifi_check (outside) and then g_callee directly at a site the guard model may restrict
# (c_g+0x14); c_ng calls ng_callee unguarded.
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
        .globl g_tab
        .section .data.g_tab,"aw",@progbits
        .type g_tab,@object
g_tab:  .word 0
        .word t1
        .word 1
        .word t2
        .size g_tab, 16

        .globl c_init
        FN c_init
        addi sp,sp,-16
        sw ra,12(sp)
        li a0,4
        li a1,8
        OSI 92
        lui t1,%hi(g_q)
        sw a0,%lo(g_q)(t1)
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
        li a0,24
        OSI 372
        lui t1,%hi(h1)
        addi t1,t1,%lo(h1)
        sw t1,4(a0)
        sw a0,12(sp)
        lui t1,%hi(g_q)
        lw a0,%lo(g_q)(t1)
        addi a1,sp,12
        li a2,-1
        OSI 100
        lw ra,28(sp)
        addi sp,sp,32
        ret
        .size c_post, .-c_post

        .globl c_postx
        FN c_postx
        addi sp,sp,-32
        sw ra,28(sp)
        sw a0,12(sp)
        lui t1,%hi(g_q)
        lw a0,%lo(g_q)(t1)
        addi a1,sp,12
        li a2,-1
        OSI 100
        lw ra,28(sp)
        addi sp,sp,32
        ret
        .size c_postx, .-c_postx

        FN task_main
        addi sp,sp,-32
        sw ra,28(sp)
        sw s0,24(sp)
1:      lui t1,%hi(g_q)
        lw a0,%lo(g_q)(t1)
        addi a1,sp,12
        li a2,-1
        OSI 116
        lw s0,12(sp)
        mv a0,s0
        call d_msg
        mv a0,s0
        call d_tab
        j 1b
        .size task_main, .-task_main

        FN d_msg
        lw a5,4(a0)
        jalr a5
        ret
        .size d_msg, .-d_msg

        FN d_tab
        lbu a5,0(a0)
        slli a5,a5,3
        lui a4,%hi(g_tab)
        addi a4,a4,%lo(g_tab)
        add a5,a5,a4
        lw a5,4(a5)
        jalr a5
        ret
        .size d_tab, .-d_tab

        .globl c_g
        FN c_g
        addi sp,sp,-16
        sw ra,12(sp)
        call wifi_check
        beqz a0,1f
        call g_callee
1:      lw ra,12(sp)
        addi sp,sp,16
        ret
        .size c_g, .-c_g

        .globl c_ng
        FN c_ng
        tail ng_callee
        .size c_ng, .-c_ng

        FN h1
        ret
        .size h1, .-h1
        FN h2
        ret
        .size h2, .-h2
        FN t1
        ret
        .size t1, .-t1
        FN t2
        ret
        .size t2, .-t2
        FN g_callee
        ret
        .size g_callee, .-g_callee
        FN ng_callee
        ret
        .size ng_callee, .-ng_callee
