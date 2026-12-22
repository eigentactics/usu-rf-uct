# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
# Registration-table control (n80-proofs2). c_reginit (entry) allocates a table, publishes it in g_regp and in an
# outside global (so the table escapes), registers r1 in it at its writer store, and creates task_reg, which calls
# through the table (the dispatcher site). Without the census r1 is leaky (ext); with it r1 runs only on task_reg.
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
        .globl g_regp
        .section .bss.g_regp,"aw",@nobits
g_regp: .space 4

        .globl c_reginit
        FN c_reginit
        addi sp,sp,-16
        sw ra,12(sp)
        li a0,32
        OSI 372
        lui t1,%hi(g_regp)
        sw a0,%lo(g_regp)(t1)
        lui t1,%hi(ext_hold)
        sw a0,%lo(ext_hold)(t1)
        lui t1,%hi(r1)
        addi t1,t1,%lo(r1)
        sw t1,8(a0)
        lui a0,%hi(task_reg)
        addi a0,a0,%lo(task_reg)
        li a3,0
        OSI 148
        lw ra,12(sp)
        addi sp,sp,16
        ret
        .size c_reginit, .-c_reginit

        FN task_reg
1:      lui t1,%hi(g_regp)
        lw a5,%lo(g_regp)(t1)
        lw a5,8(a5)
        jalr a5
        j 1b
        .size task_reg, .-task_reg

        FN r1
        ret
        .size r1, .-r1
