# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
# Node-lane controls for ptsto.py (set C): smeared stores and block copies.
        .option nopic
        .macro ALLOC size
        lui a5,%hi(g_osi_funcs_p)
        lw a5,%lo(g_osi_funcs_p)(a5)
        li a0,\size
        lw a5,372(a5)
        jalr a5
        .endm
        .section .bss.g_arr,"aw",@nobits
        .globl g_arr
g_arr:  .space 64
        .section .bss.g_cp,"aw",@nobits
        .globl g_cp
g_cp:   .space 64
        .section .text.s_put,"ax",@progbits
        .globl s_put
        .type s_put,@function
s_put:                         # stores a node at an unknown index of g_arr
        addi sp,sp,-16
        sw ra,12(sp)
        mv s1,a1
        ALLOC 1008
        lui a5,%hi(g_arr)
        addi a5,a5,%lo(g_arr)
        slli a4,s1,2
        add a5,a5,a4
        sw a0,0(a5)
        lw ra,12(sp)
        addi sp,sp,16
        ret
        .size s_put, .-s_put
        .section .text.s_get,"ax",@progbits
        .globl s_get
        .type s_get,@function
s_get:                         # WRITE node+0: g_arr+8 read at a known offset
        lui a5,%hi(g_arr+8)
        lw a5,%lo(g_arr+8)(a5)
        sw zero,0(a5)
        ret
        .size s_get, .-s_get
        .section .text.c_put,"ax",@progbits
        .globl c_put
        .type c_put,@function
c_put:                         # copies a stack word holding a node into g_cp+0..15
        addi sp,sp,-32
        sw ra,28(sp)
        ALLOC 1008
        sw a0,12(sp)
        lui a0,%hi(g_cp)
        addi a0,a0,%lo(g_cp)
        addi a1,sp,4
        li a2,16
        call memcpy
        lw ra,28(sp)
        addi sp,sp,32
        ret
        .size c_put, .-c_put
        .section .text.c_get,"ax",@progbits
        .globl c_get
        .type c_get,@function
c_get:                         # WRITE node+50: g_cp+8 read at a known offset
        lui a5,%hi(g_cp+8)
        lw a5,%lo(g_cp+8)(a5)
        sb zero,50(a5)
        ret
        .size c_get, .-c_get
