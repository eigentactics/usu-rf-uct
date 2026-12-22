# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
# --ind-arity controls (controls-stack.sh): a callback of type int (*)(int) kept in g_cb (registered from outside:
# reg_cb is an entry) is called with a0 = 0 while a1 still holds &g_obj (the coex_schm_change_phase+0x126 shape).
# CASE=1: with ind_ctl.json (1 argument at the site) g_obj does not escape; without it a1 escapes.
# CASE=2: a0 = &g_obj: g_obj escapes either way.
# CASE=3: fire(x, p) makes the call with a0 = 0 and its parameter p left in a1; caller keeps &g_obj in its frame and
# passes the frame address as p (the stack summary path): with ind_ctl3.json the frame does not escape.
        .option nopic
        .section .text.reg_cb,"ax",@progbits
        .globl reg_cb
        .type reg_cb,@function
reg_cb:
        lui a5,%hi(g_cb)
        sw a0,%lo(g_cb)(a5)
        ret
        .size reg_cb, .-reg_cb
        .section .text.fire,"ax",@progbits
        .globl fire
        .type fire,@function
fire:                           # (x, p)
        addi sp,sp,-16
        sw ra,12(sp)
        lui a5,%hi(g_cb)
        lw a5,%lo(g_cb)(a5)
        beqz a5,1f
        .if CASE == 1
        lui a1,%hi(g_obj)
        addi a1,a1,%lo(g_obj)
        li a0,0
        .elseif CASE == 2
        lui a0,%hi(g_obj)
        addi a0,a0,%lo(g_obj)
        .else
        li a0,0
        .endif
        jalr a5
1:      li a0,0
        lw ra,12(sp)
        addi sp,sp,16
        ret
        .size fire, .-fire
        .if CASE == 3
        .section .text.caller,"ax",@progbits
        .globl caller
        .type caller,@function
caller:
        addi sp,sp,-16
        sw ra,12(sp)
        lui a5,%hi(g_obj)
        addi a5,a5,%lo(g_obj)
        sw a5,4(sp)
        addi a1,sp,4
        li a0,0
        call fire
        lw a5,4(sp)
        sw zero,0(a5)
        li a0,0
        lw ra,12(sp)
        addi sp,sp,16
        ret
        .size caller, .-caller
        .endif
        .section .bss.g_cb,"aw",@nobits
g_cb:   .zero 4
        .section .bss.g_obj,"aw",@nobits
        .globl g_obj
g_obj:  .zero 64
