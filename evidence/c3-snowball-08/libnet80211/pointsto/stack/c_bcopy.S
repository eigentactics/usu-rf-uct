# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
# Byte-copy guard controls (controls-stack.sh; ruling 2026-12-22: byte-copy loops are block copies). binit stores a
# node into g_src word 0. CASE=1: bcopy copies 4 bytes of g_src to an untracked destination in a counted lbu/sb loop:
# the node escapes (bytecopy-to-untracked). CASE=2: the same loop copies into g_d; the reload of g_d's word writes
# node+40. CASE=3: a strcpy-style loop (stop at a zero byte, the byte compared before the store) to an untracked
# destination: the node escapes. CASE=4: one byte at g_src+4 (word 1, a scalar) to an untracked destination: only
# the word holding that byte counts, so nothing escapes. CASE=5: one byte of g_src word 0 (the node) stored at
# g_d+4; the reload of g_d word 0 writes node+40 only if the store smears g_d (--bytecopy-offsets: it does not).
# CASE=6: the byte stored at g_d+1 overlaps word 0: the reload is a writer either way.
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

        .section .text.bcopy,"ax",@progbits
        .globl bcopy
        .type bcopy,@function
bcopy:                          # (dst)
        .if CASE == 2 || CASE >= 5
        lui a0,%hi(g_d)
        addi a0,a0,%lo(g_d)
        .endif
        lui a1,%hi(g_src)
        addi a1,a1,%lo(g_src)
        .if CASE == 5
        lbu a4,0(a1)
        sb a4,4(a0)
        .elseif CASE == 6
        lbu a4,0(a1)
        sb a4,1(a0)
        .elseif CASE == 4
        lbu a4,4(a1)            # one byte of g_src word 1 (a scalar; word 0 holds the node)
        sb a4,0(a0)
        .elseif CASE == 3
1:      lbu a4,0(a1)
        beqz a4,2f              # the byte is compared before it is stored (narrowed on the edge)
        sb a4,0(a0)
        addi a1,a1,1
        addi a0,a0,1
        j 1b
2:
        .else
        li a2,4
1:      lbu a4,0(a1)
        addi a1,a1,1
        sb a4,0(a0)
        addi a0,a0,1
        addi a2,a2,-1
        bnez a2,1b
        .endif
        .if CASE == 2 || CASE >= 5
        lui a5,%hi(g_d)
        lw a5,%lo(g_d)(a5)
        sw zero,40(a5)
        .endif
        li a0,0
        ret
        .size bcopy, .-bcopy

        .section .bss.g_src,"aw",@nobits
g_src:  .zero 8
        .section .bss.g_d,"aw",@nobits
g_d:    .zero 8
