# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
# pt-getie: review 95's extra --bl-arith-clears controls (its ctl/c_r95.S, unchanged below), run by controls-retm.sh.
# CASE=2 is a documented limit: a net-identity chain (addi 1; addi -1) is a byte copy the rule does not see.
# review 95 extra controls for --bl-arith-clears. binit stores a node into g_src word 0; bump(dst) copies from g_src to dst.
#   CASE=1: pointer+4 copied by halfwords: low half lhu/addi 4/sh, high half lhu/sh. Must escape (high half is a copy).
#   CASE=2: lbu, addi 1, addi -1, sb: a net copy of the byte (round trip). Documents the rule's limit.
#   CASE=3: byte-copy loop over 4 bytes with addi on the pointer registers only. Must escape.
#   CASE=4: lhu, addi 1 into a4, then mv back of the ORIGINAL (a3) via a join: sh of a value that is tagged on one path.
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
bump:                           # (dst, flag)
        lui a5,%hi(g_src)
        addi a5,a5,%lo(g_src)
        .if CASE == 1
        lhu a3,0(a5)
        addi a3,a3,4
        sh a3,0(a0)
        lhu a3,2(a5)
        sh a3,2(a0)
        .elseif CASE == 2
        lbu a3,0(a5)
        addi a3,a3,1
        addi a3,a3,-1
        sb a3,0(a0)
        .elseif CASE == 3
        addi a2,a5,4
1:      lbu a3,0(a5)
        sb a3,0(a0)
        addi a5,a5,1
        addi a0,a0,1
        bne a5,a2,1b
        .elseif CASE == 4
        lhu a3,0(a5)
        addi a4,a3,1
        beqz a1,2f
        mv a4,a3
2:      sh a4,0(a0)
        .endif
        li a0,0
        ret
        .size bump, .-bump

        .section .bss.g_src,"aw",@nobits
        .globl g_src
g_src:  .zero 8
