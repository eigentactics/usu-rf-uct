# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
# pt-getie: review 100's control (its c_qframe.S): c_queue.S with an own-frame address (sp+20) in the item word sp+12;
# the site is qpost+0x2c (queue_more.json). With --queue-items the frame must still escape (g_out, stack-escape).
        .option nopic
        .section .text.qpost,"ax",@progbits
        .globl qpost
        .type qpost,@function
qpost:
        addi sp,sp,-48
        sw ra,44(sp)
        sw a0,8(sp)
        addi a5,sp,20
        sw a5,12(sp)
        lui a5,%hi(g_out)
        addi a5,a5,%lo(g_out)
        sw a5,20(sp)
        sw zero,4(sp)
        lui a5,%hi(g_osi_funcs_p)
        lw a5,%lo(g_osi_funcs_p)(a5)
        lui a4,%hi(g_q)
        lw a0,%lo(g_q)(a4)
        .if CASE == 3
        lw a5,120(a5)
        .elseif CASE == 2
        lw a5,112(a5)
        .else
        lw a5,104(a5)
        .endif
        addi a2,sp,4
        addi a1,sp,8
        jalr a5
        lw ra,44(sp)
        addi sp,sp,48
        ret
        .size qpost, .-qpost
        .section .bss.g_q,"aw",@nobits
        .globl g_q
g_q:    .zero 4
        .section .bss.g_in,"aw",@nobits
        .globl g_in
g_in:   .zero 16
        .section .bss.g_out,"aw",@nobits
        .globl g_out
g_out:  .zero 16
