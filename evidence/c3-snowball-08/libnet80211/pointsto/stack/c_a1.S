# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
# pt-getie --a1-live controls (controls-retm.sh; the hostap_add_in_mac_list shape: a value left in a1 spreads through a
# shared callee's RET1 to every caller). pass1 returns at once, so a1 passes through it unwritten. c1 calls pass1
# with a1 = &g_obj; c2 calls pass1 with a1 = 0 and hands the a1 it gets back to an external (ext_sink). c1 and c2 are
# entries declared scalar in the refs file unless noted.
#   CASE=1: c1 never reads a1 after the call and returns: g_obj does not escape with the option (escapes without);
#   CASE=2: c1 hands its a1 to ext_sink after the call: g_obj escapes;
#   CASE=3: pass1 hands its a1 to ext_sink before returning (it reads a1): g_obj escapes;
#   CASE=4: c1 reaches pass1 through mid, which tail-calls it, and never reads a1: no escape with the option;
#   CASE=7: as 4, but c1 hands its a1 to ext_sink after calling mid, and c2 does not call pass1: g_obj escapes (the
#           tail caller's reader is pass1's only reader);
#   CASE=5: as 1, but c1 is a non-void entry (refs '-'): its outside caller may read a1: g_obj escapes;
#   CASE=6: pass1 itself leaves &g_obj in a1; c1 stores pass1's address in g_fp and c2 calls it through g_fp, then
#           hands its a1 to ext_sink: pass1 is address-taken (and an indirect callee): g_obj escapes.
        .option nopic
        .section .text.c1,"ax",@progbits
        .globl c1
        .type c1,@function
c1:
        addi sp,sp,-16
        sw ra,12(sp)
        .if CASE != 6
        lui a1,%hi(g_obj)
        addi a1,a1,%lo(g_obj)
        .endif
        li a0,0
        .if CASE == 4 || CASE == 7
        call mid
        .else
        call pass1
        .endif
        .if CASE == 2 || CASE == 7
        mv a0,a1
        call ext_sink
        .endif
        .if CASE == 6
        lui a5,%hi(pass1)
        addi a5,a5,%lo(pass1)
        lui a4,%hi(g_fp)
        sw a5,%lo(g_fp)(a4)
        .endif
        li a0,0
        lw ra,12(sp)
        addi sp,sp,16
        ret
        .size c1, .-c1

        .section .text.c2,"ax",@progbits
        .globl c2
        .type c2,@function
c2:
        addi sp,sp,-16
        sw ra,12(sp)
        li a0,0
        li a1,0
        .if CASE == 6
        lui a5,%hi(g_fp)
        lw a5,%lo(g_fp)(a5)
        jalr a5
        .elseif CASE != 7
        call pass1
        .endif
        mv a0,a1
        call ext_sink
        li a0,0
        lw ra,12(sp)
        addi sp,sp,16
        ret
        .size c2, .-c2

        .section .text.mid,"ax",@progbits
        .type mid,@function
mid:
        tail pass1
        .size mid, .-mid

        .section .text.pass1,"ax",@progbits
        .type pass1,@function
pass1:
        .if CASE == 3
        addi sp,sp,-16
        sw ra,12(sp)
        sw a1,8(sp)
        mv a0,a1
        call ext_sink
        lw a1,8(sp)
        lw ra,12(sp)
        addi sp,sp,16
        .endif
        .if CASE == 6
        lui a1,%hi(g_obj)
        addi a1,a1,%lo(g_obj)
        .endif
        li a0,0
        ret
        .size pass1, .-pass1

        .section .bss.g_obj,"aw",@nobits
        .globl g_obj
g_obj:  .zero 16
        .section .bss.g_fp,"aw",@nobits
        .globl g_fp
g_fp:   .zero 4
