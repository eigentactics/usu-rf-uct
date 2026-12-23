# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
# --ind-multi-ext controls (controls-stack.sh; pt-wpafuncs). The cnx_sta_associated+0xf0 shape: an indirect call whose
# target register holds, by path, the address of one of two undefined symbols (ESP-IDF functions with ext-table
# entries), called with a0 = &g_obj. mx(sel, p): p (a1) is an entry parameter (untracked).
# CASE=1: ext_a or ext_b, both read a0 only (mext_ctl.json): with the option g_obj does not escape; without it the
#         call is unresolved and g_obj escapes (indirect-unresolved).
# CASE=2: the same code with mext_ctl_r.json, where ext_b retains a0: g_obj escapes (ext-retain:ext_b) with the option.
# CASE=3: ext_a or a target loaded from untracked memory: stays unresolved with the option.
# CASE=4: ext_a or ext_u, an undefined symbol with no ext-table entry: stays unresolved with the option.
# CASE=5: as CASE=1, then the result is stored through p; with mext_ctl_d.json ext_a returns its argument (derived)
#         and ext_b a scalar: the join keeps &g_obj in a0, so g_obj escapes (store-through-untracked).
# CASE=6: the tail-call form (jr, the cnx_sta_associated+0xf0 form), mext_ctl.json: g_obj does not escape.
# CASE=7: the tail-call form with mext_ctl_d.json: the joined return (&g_obj from ext_a) is mx's return to its
#         outside caller, so g_obj escapes (return-to-external).
        .option nopic
        .section .text.mx,"ax",@progbits
        .globl mx
        .type mx,@function
mx:
        addi sp,sp,-16
        sw ra,12(sp)
        sw s0,8(sp)
        mv s0,a1
        beqz a0,1f
        lui a5,%hi(ext_a)
        addi a5,a5,%lo(ext_a)
        j 2f
1:
        .if CASE == 3
        lw a5,0(a1)
        .elseif CASE == 4
        lui a5,%hi(ext_u)
        addi a5,a5,%lo(ext_u)
        .else
        lui a5,%hi(ext_b)
        addi a5,a5,%lo(ext_b)
        .endif
2:
        lui a0,%hi(g_obj)
        addi a0,a0,%lo(g_obj)
        .if CASE >= 6
        lw s0,8(sp)
        lw ra,12(sp)
        addi sp,sp,16
        jr a5
        .endif
        jalr a5
        .if CASE == 5
        sw a0,0(s0)
        .endif
        li a0,0
        lw s0,8(sp)
        lw ra,12(sp)
        addi sp,sp,16
        ret
        .size mx, .-mx
        .section .bss.g_obj,"aw",@nobits
        .globl g_obj
g_obj:  .zero 64
