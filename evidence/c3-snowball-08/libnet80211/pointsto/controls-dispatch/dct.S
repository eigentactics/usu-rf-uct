# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
# ctx-fix named-table controls. task_t (created by c_tinit) calls through word 4 of one of two initialised tables,
# g_ta {0, t_a} or g_tb {0, t_b}, chosen by g_sel: one dispatcher site, several tables. c_tsel (entry) sets g_sel.
# dctalias.S's c_alias (entry) stores a string address into g_ta+0 (an exact-offset non-function atom).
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
        .globl g_sel
        .section .bss.g_sel,"aw",@nobits
g_sel:  .space 4
        .globl g_ta
        .section .data.g_ta,"aw",@progbits
        .type g_ta,@object
g_ta:   .word 0
        .word t_a
        .size g_ta, 8
        .section .data.g_tb,"aw",@progbits
        .type g_tb,@object
g_tb:   .word 0
        .word t_b
        .size g_tb, 8

        .globl c_tinit
        FN c_tinit
        addi sp,sp,-16
        sw ra,12(sp)
        lui a0,%hi(task_t)
        addi a0,a0,%lo(task_t)
        li a3,0
        OSI 148
        lw ra,12(sp)
        addi sp,sp,16
        ret
        .size c_tinit, .-c_tinit

        .globl c_tsel
        FN c_tsel
        lui t1,%hi(g_sel)
        sw a0,%lo(g_sel)(t1)
        ret
        .size c_tsel, .-c_tsel

        FN task_t
1:      lui t1,%hi(g_sel)
        lw a4,%lo(g_sel)(t1)
        lui a5,%hi(g_ta)
        addi a5,a5,%lo(g_ta)
        beqz a4,2f
        lui a5,%hi(g_tb)
        addi a5,a5,%lo(g_tb)
2:      lw a5,4(a5)
        jalr a5
        j 1b
        .size task_t, .-task_t

        FN t_a
        ret
        .size t_a, .-t_a
        FN t_b
        ret
        .size t_b, .-t_b
