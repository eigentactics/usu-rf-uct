# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
# --osi-event-copy controls (controls-stack.sh). post_evt keeps &g_obj in frame slot sp+4 and a scalar in sp+8, then
# calls the adapter's _event_post (slot 180) with data = sp+8, size 4 (the wifi_event_post shape).
# CASE=1: as described: with the option g_obj does not escape; without it the frame escapes (stack-escape).
# CASE=2: data = sp+4: the copied bytes hold &g_obj, which escapes (osi-event-copy).
# CASE=3: size from the caller's a1 (unbounded): the frame escapes as before.
# CASE=4: data = sp+8, size 8: sp+8..15 holds no pointer, so g_obj still does not escape.
# CASE=5..7: the same through an in-model wrapper wpost(id, data, size) that makes the adapter call (the stack
# summary path, --stack-summaries): CASE=5 posts sp+8 (size 4): g_obj does not escape; CASE=6 posts sp+4: g_obj
# escapes (stack-read); CASE=7 passes the caller's unbounded a1 as the size: the frame escapes.
        .option nopic
        .section .text.post_evt,"ax",@progbits
        .globl post_evt
        .type post_evt,@function
post_evt:                       # (x, n)
        addi sp,sp,-32
        sw ra,28(sp)
        mv t1,a1
        lui a5,%hi(g_obj)
        addi a5,a5,%lo(g_obj)
        sw a5,4(sp)
        sw a0,8(sp)
        .if CASE >= 5
        li a0,18
        .if CASE == 6
        addi a1,sp,4
        .else
        addi a1,sp,8
        .endif
        .if CASE == 7
        mv a2,t1
        .else
        li a2,4
        .endif
        call wpost
        .else
        lui a5,%hi(g_osi_funcs_p)
        lw a5,%lo(g_osi_funcs_p)(a5)
        lw a5,180(a5)
        lui a0,%hi(g_base)
        lw a0,%lo(g_base)(a0)
        li a1,18
        .if CASE == 2
        addi a2,sp,4
        .else
        addi a2,sp,8
        .endif
        .if CASE == 3
        mv a3,t1
        .elseif CASE == 4
        li a3,8
        .else
        li a3,4
        .endif
        li a4,-1
        jalr a5
        .endif
        lw a5,4(sp)
        sw zero,0(a5)           # keeps the slot live after the call
        li a0,0
        lw ra,28(sp)
        addi sp,sp,32
        ret
        .size post_evt, .-post_evt
        .if CASE >= 5
        .section .text.wpost,"ax",@progbits
        .globl wpost
        .type wpost,@function
wpost:                          # (id, data, size): the wifi_event_post shape
        lui a5,%hi(g_osi_funcs_p)
        lw a5,%lo(g_osi_funcs_p)(a5)
        addi sp,sp,-16
        sw ra,12(sp)
        mv a3,a2
        mv a2,a1
        mv a1,a0
        lui a0,%hi(g_base)
        lw a0,%lo(g_base)(a0)
        lw a5,180(a5)
        li a4,-1
        jalr a5
        lw ra,12(sp)
        addi sp,sp,16
        ret
        .size wpost, .-wpost
        .endif
        .section .bss.g_obj,"aw",@nobits
        .globl g_obj
g_obj:  .zero 64
        .section .bss.g_base,"aw",@nobits
g_base: .zero 4
