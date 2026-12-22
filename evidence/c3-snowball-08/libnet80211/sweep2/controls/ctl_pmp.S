# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
# guardnn_pmp.py controls. Each function calls `callee` once; expected.txt gives the verdict with the
# [P-abort-PMP] rule and with plain guardnn.py.
        .option nopic
        .text
        .section .text.p_load,"ax",@progbits
        .globl p_load
p_load:                        # NN: a0 dereferenced (load, offset 8) before the call
        lw a1,8(a0)
        call callee
        ret
        .section .text.p_store,"ax",@progbits
        .globl p_store
p_store:                       # NN: store through a0 at offset 2047
        sb zero,2047(a0)
        call callee
        ret
        .section .text.p_copy,"ax",@progbits
        .globl p_copy
p_copy:                        # NN: dereference of a copy (s0) marks a0 too; s0 survives a call
        addi sp,sp,-16
        sw s0,0(sp)
        sw ra,4(sp)
        mv s0,a0
        lbu a5,1(s0)
        call other
        mv a0,s0
        call callee
        lw s0,0(sp)
        lw ra,4(sp)
        addi sp,sp,16
        ret
        .section .text.n_negoff,"ax",@progbits
        .globl n_negoff
n_negoff:                      # NOT-NN: negative offset (0 - 4 wraps above 0x20000000)
        lw a1,-4(a0)
        call callee
        ret
        .section .text.n_selfload,"ax",@progbits
        .globl n_selfload
n_selfload:                    # NOT-NN: the load redefines its own base
        lw a0,8(a0)
        call callee
        ret
        .section .text.n_onepath,"ax",@progbits
        .globl n_onepath
n_onepath:                     # NOT-NN: dereference on one path only
        beqz a1, 1f
        lw a2,0(a0)
1:      call callee
        ret
        .section .text.n_callclob,"ax",@progbits
        .globl n_callclob
n_callclob:                    # NOT-NN: dereference, then a call clobbers a0
        lw a1,0(a0)
        call other
        call callee
        ret
        .section .text.n_otherbase,"ax",@progbits
        .globl n_otherbase
n_otherbase:                   # NOT-NN: the dereferenced register is a1, the call passes a0
        lw a2,0(a1)
        call callee
        ret
        .section .text.n_spbase,"ax",@progbits
        .globl n_spbase
n_spbase:                      # NOT-NN: a stack access says nothing about a0
        sw a0,0(sp)
        call callee
        ret
        .section .text.r78_copyload,"ax",@progbits
        .globl r78_copyload
r78_copyload:                  # NOT-NN: a0 overwritten by a load through its own copy s1 (review 78)
        mv s1,a0
        lw a0,0(s1)
        call callee
        ret
