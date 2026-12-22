# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
# --subword-store-scalar controls (controls-stack.sh). ginit stores &g_obj into g_h. Through an untracked pointer
# (a parameter from outside), CASE=1 bstore stores the low byte of a word loaded from g_h (the
# ieee80211_assoc_req_construct+0x232 shape: no escape with the option); CASE=2 pstore stores &g_obj bytewise
# with shifts (a packed struct: the guard keeps the value, g_obj escapes); CASE=3 zero-extends the loaded word's low
# half (slli 16; srli 16) and stores it with sh (no upper part extracted: no escape).
        .option nopic
        .section .text.ginit,"ax",@progbits
        .globl ginit
        .type ginit,@function
ginit:
        lui a5,%hi(g_obj)
        addi a5,a5,%lo(g_obj)
        lui a4,%hi(g_h)
        sw a5,%lo(g_h)(a4)
        li a0,0
        ret
        .size ginit, .-ginit

        .section .text.ustore,"ax",@progbits
        .globl ustore
        .type ustore,@function
ustore:                         # (dst): dst is untracked
        .if CASE == 1
        lui a5,%hi(g_h)
        lw a5,%lo(g_h)(a5)
        sb a5,1(a0)
        .elseif CASE == 3
        lui a5,%hi(g_h)
        lw a5,%lo(g_h)(a5)
        slli a5,a5,16           # zext.h: the low half only (no upper part extracted) ...
        li a4,15                # ... with an unrelated instruction in between, as GCC schedules it
        srli a5,a5,16
        sh a5,2(a0)
        .else
        lui a5,%hi(g_obj)
        addi a5,a5,%lo(g_obj)
        sb a5,0(a0)
        srli a4,a5,8
        sb a4,1(a0)
        srli a4,a5,16
        sb a4,2(a0)
        srli a4,a5,24
        sb a4,3(a0)
        .endif
        li a0,0
        ret
        .size ustore, .-ustore

        .section .bss.g_h,"aw",@nobits
g_h:    .zero 4
        .section .bss.g_obj,"aw",@nobits
        .globl g_obj
g_obj:  .zero 64
