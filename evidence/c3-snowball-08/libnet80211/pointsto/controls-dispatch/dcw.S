# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
# ctx-fix "closed_words" control. c_cwinit (entry) allocates a 24-byte message, keeps it in g_msgp, registers rc1
# at its census writer store (msg+4), and only then publishes the message in an outside global: the message
# escapes after the store, so rc1 reaches outside code through the escape closure. task_cw (created here) calls
# msg->fn, the dispatcher site. Without "closed_words" rc1 is leaky (ext); with it rc1 runs only on task_cw.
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
        .globl g_msgp
        .section .bss.g_msgp,"aw",@nobits
g_msgp: .space 4

        .globl c_cwinit
        FN c_cwinit
        addi sp,sp,-16
        sw ra,12(sp)
        li a0,24
        OSI 372
        lui t1,%hi(g_msgp)
        sw a0,%lo(g_msgp)(t1)
        lui t1,%hi(rc1)
        addi t1,t1,%lo(rc1)
        sw t1,4(a0)
        lui t1,%hi(ext_hold2)
        sw a0,%lo(ext_hold2)(t1)
        lui a0,%hi(task_cw)
        addi a0,a0,%lo(task_cw)
        li a3,0
        OSI 148
        lw ra,12(sp)
        addi sp,sp,16
        ret
        .size c_cwinit, .-c_cwinit

        FN task_cw
1:      lui t1,%hi(g_msgp)
        lw a0,%lo(g_msgp)(t1)
        lw a5,4(a0)
        jalr a5
        j 1b
        .size task_cw, .-task_cw

        .globl rc1
        FN rc1
        ret
        .size rc1, .-rc1
