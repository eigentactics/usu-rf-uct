# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
# ptsto.py controls, set B (escapes). A node handed to an external function escapes; afterwards a
# store through any pointer loaded from untracked memory may hit it and must be listed.
        .option nopic
        .section .text.b_escape,"ax",@progbits
        .globl b_escape
        .type b_escape,@function
b_escape:
        addi sp,sp,-16
        sw ra,12(sp)
        lui a5,%hi(g_osi_funcs_p)
        lw a5,%lo(g_osi_funcs_p)(a5)
        li a0,1008
        lw a5,372(a5)
        jalr a5
        call ext_sink
        lw ra,12(sp)
        addi sp,sp,16
        ret
        .size b_escape, .-b_escape
        .section .text.b_untracked,"ax",@progbits
        .globl b_untracked
        .type b_untracked,@function
b_untracked:                   # WRITE (node via ESC): pointer loaded from an untracked object
        lw a5,8(a0)
        sw zero,0(a5)
        ret
        .size b_untracked, .-b_untracked
