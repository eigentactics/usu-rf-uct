# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
# pt-getie --bl-arith-clears controls (controls-retm.sh; the offchan_txop_start+0x370 shape). binit stores a node into
# g_src word 0. bump(dst) loads the halfword at g_src+0 (part of the node pointer) and stores it to an untracked
# destination (its argument):
#   CASE=1: lhu, addi 1, sh (a counter increment): no escape with the option (bytecopy-to-untracked without);
#   CASE=2: lhu, sh (a plain copy): the node escapes either way;
#   CASE=3: lhu, addi 0 (a move), sh: the node escapes either way;
#   CASE=4: lbu, addi 1 into a second register, but the original loaded byte is stored: the node escapes either way.
        .option nopic
        .macro OSI slot
        lui a5,%hi(g_osi_funcs_p)
        lw a5,%lo(g_osi_funcs_p)(a5)
        lw a5,\slot(a5)
        jalr a5
        .endm
        .section .text.binit,"ax",@progbits
        .globl binit
        .type binit,@function
binit:
        addi sp,sp,-16
        sw ra,12(sp)
        li a0,1008
        OSI 372
        lui a5,%hi(g_src)
        sw a0,%lo(g_src)(a5)
        li a0,0
        lw ra,12(sp)
        addi sp,sp,16
        ret
        .size binit, .-binit

        .section .text.bump,"ax",@progbits
        .globl bump
        .type bump,@function
bump:                           # (dst)
        lui a5,%hi(g_src)
        addi a5,a5,%lo(g_src)
        .if CASE == 4
        lbu a3,0(a5)
        addi a4,a3,1
        sb a3,0(a0)
        .else
        lhu a3,0(a5)
        .if CASE == 1
        addi a3,a3,1
        .elseif CASE == 3
        addi a3,a3,0
        .endif
        sh a3,0(a0)
        .endif
        li a0,0
        ret
        .size bump, .-bump

        .section .bss.g_src,"aw",@nobits
        .globl g_src
g_src:  .zero 8
