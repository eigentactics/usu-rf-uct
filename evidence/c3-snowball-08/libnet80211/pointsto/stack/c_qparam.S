# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
# pt-getie: review 100's control (its c_qparam.S), run by controls-retm.sh with queue_more.json.
# review 100 control: the caller's frame address is the queued parameter (the IPC-message shape of pp_post's callers)
        .option nopic
        .section .text.qpost2,"ax",@progbits
        .globl qpost2
        .type qpost2,@function
qpost2:
        addi sp,sp,-32
        sw ra,28(sp)
        sw a0,8(sp)
        sw a1,12(sp)
        sw zero,4(sp)
        lui a5,%hi(g_osi_funcs_p)
        lw a5,%lo(g_osi_funcs_p)(a5)
        lui a4,%hi(g_q)
        lw a0,%lo(g_q)(a4)
        lw a5,104(a5)
        addi a2,sp,4
        addi a1,sp,8
        jalr a5
        lw ra,28(sp)
        addi sp,sp,32
        ret
        .size qpost2, .-qpost2
        .section .text.qcall,"ax",@progbits
        .globl qcall
        .type qcall,@function
qcall:
        addi sp,sp,-32
        sw ra,28(sp)
        lui a5,%hi(g_m)
        addi a5,a5,%lo(g_m)
        sw a5,8(sp)
        li a0,32
        addi a1,sp,8
        call qpost2
        lw ra,28(sp)
        addi sp,sp,32
        ret
        .size qcall, .-qcall
        .section .bss.g_q,"aw",@nobits
        .globl g_q
g_q:    .zero 4
        .section .bss.g_m,"aw",@nobits
        .globl g_m
g_m:    .zero 16
