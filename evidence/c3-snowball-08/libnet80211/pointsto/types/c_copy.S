# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
# pt-types control for --copy-exact (types/controls-types.sh): nothing else escapes the node here.
# Allocation: f_mk returns a fresh node (slot 372, size 1008). Every function here is global, so without
# --entry-refs each one is an external entry point whose parameters are X | ESC.
        .option nopic
        .macro OSI slot
        lui a5,%hi(g_osi_funcs_p)
        lw a5,%lo(g_osi_funcs_p)(a5)
        lw a5,\slot(a5)
        jalr a5
        .endm
        .macro FN name
        .section .text.\name,"ax",@progbits
        .globl \name
        .type \name,@function
\name:
        .endm

FN f_mk                         # returns a node or NULL
        addi sp,sp,-16
        sw ra,12(sp)
        li a0,1008
        OSI 372
        lw ra,12(sp)
        addi sp,sp,16
        ret
        .size f_mk, .-f_mk

FN f_copy                       # --copy-exact: copy 4 bytes of node+0 (never a pointer) into untracked a0
        addi sp,sp,-16
        sw ra,12(sp)
        sw s0,8(sp)
        sw s1,4(sp)
        mv s1,a0
        call f_mk
        mv s0,a0
        beqz a0,1f
        call f_mk
        sw a0,8(s0)             # node+8 holds a node
        mv a0,s1
        mv a1,s0
        li a2,4
        call memcpy             # without --copy-exact the copy carries node+8's node into untracked memory
1:      lw s1,4(sp)
        lw s0,8(sp)
        lw ra,12(sp)
        addi sp,sp,16
        ret
        .size f_copy, .-f_copy

