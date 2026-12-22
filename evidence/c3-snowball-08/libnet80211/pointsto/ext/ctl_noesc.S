# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
# pt-arity controls, set noesc: with ctl_table.json nothing here escapes. Each function allocates a
# node (slot 372, size 1008) and hands it to one tabled external.
        .option nopic
        .macro ALLOC
        lui a5,%hi(g_osi_funcs_p)
        lw a5,%lo(g_osi_funcs_p)(a5)
        li a0,1008
        lw a5,372(a5)
        jalr a5
        .endm
        .section .text.n_read,"ax",@progbits
        .globl n_read
        .type n_read,@function
n_read:                         # ext_read(node): reads only (nargs 1, no retain, no write)
        addi sp,sp,-16
        sw ra,12(sp)
        sw s0,8(sp)
        ALLOC
        mv s0,a0
        call ext_read
        lw ra,12(sp)
        lw s0,8(sp)
        addi sp,sp,16
        ret
        .size n_read, .-n_read
        .section .text.n_arity,"ax",@progbits
        .globl n_arity
        .type n_arity,@function
n_arity:                        # the node sits in a1, but ext_noargs takes no arguments
        addi sp,sp,-16
        sw ra,12(sp)
        ALLOC
        mv a1,a0
        call ext_noargs
        lw ra,12(sp)
        addi sp,sp,16
        ret
        .size n_arity, .-n_arity
        .section .text.n_fill,"ax",@progbits
        .globl n_fill
        .type n_fill,@function
n_fill:                         # ext_fill(node+16, 6): writes bytes [0, 6) of its a0 = node+16..+21
        addi sp,sp,-16
        sw ra,12(sp)
        ALLOC
        addi a0,a0,16
        li a1,6
        call ext_fill
        lw ra,12(sp)
        addi sp,sp,16
        ret
        .size n_fill, .-n_fill
        .section .text.n_derive,"ax",@progbits
        .globl n_derive
        .type n_derive,@function
n_derive:                       # p = ext_derive(node) points into the node (unknown offset); *p = 0
        addi sp,sp,-16
        sw ra,12(sp)
        ALLOC
        call ext_derive
        sw zero,0(a0)
        lw ra,12(sp)
        addi sp,sp,16
        ret
        .size n_derive, .-n_derive
        .section .text.n_untracked,"ax",@progbits
        .globl n_untracked
        .type n_untracked,@function
n_untracked:                    # a store through a pointer loaded from untracked memory: a node writer only if the node escaped
        lw a5,8(a0)
        sw zero,0(a5)
        ret
        .size n_untracked, .-n_untracked
        .section .text.n_xfer,"ax",@progbits
        .globl n_xfer
        .type n_xfer,@function
n_xfer:                         # b->8 = a; ext_xfer(b, g_xbuf): b's contents (a node pointer) are copied into g_xbuf
        addi sp,sp,-16
        sw ra,12(sp)
        sw s0,8(sp)
        ALLOC
        mv s0,a0
        ALLOC
        sw s0,8(a0)
        lui a1,%hi(g_xbuf)
        addi a1,a1,%lo(g_xbuf)
        call ext_xfer
        lw ra,12(sp)
        lw s0,8(sp)
        addi sp,sp,16
        ret
        .size n_xfer, .-n_xfer
        .section .text.n_xload,"ax",@progbits
        .globl n_xload
        .type n_xload,@function
n_xload:                        # *(g_xbuf word) = 0: a node writer only if the node pointer reached g_xbuf
        lui a5,%hi(g_xbuf)
        lw a5,%lo(g_xbuf+4)(a5)
        sw zero,0(a5)
        ret
        .size n_xload, .-n_xload
        .section .bss.g_xbuf,"aw",@nobits
        .globl g_xbuf
        .type g_xbuf,@object
g_xbuf: .zero 16
        .size g_xbuf, 16
