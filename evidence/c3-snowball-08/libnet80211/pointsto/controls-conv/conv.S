# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
# convergence control: f returns its argument; c0 passes an unknown value (loaded from an outside
# global), c1..c6 pass six distinct constants and read f's result back. A join that drops constants
# when it widens, then re-adds them, makes PARAM(f) and RET(f) change every pass.
    .section .text.f,"ax",@progbits
    .globl f
    .type f,@function
f:  ret
    .size f, .-f
    .section .text.c0,"ax",@progbits
    .globl c0
    .type c0,@function
c0: addi sp,sp,-16
    sw ra,12(sp)
    lui a0,%hi(ext_word)
    lw a0,%lo(ext_word)(a0)
    call f
    lui a5,%hi(g_out)
    sw a0,%lo(g_out)(a5)
    lw ra,12(sp)
    addi sp,sp,16
    ret
    .size c0, .-c0
    .macro CALLER name, k
    .section .text.\name,"ax",@progbits
    .globl \name
    .type \name,@function
\name: addi sp,sp,-16
    sw ra,12(sp)
    li a0,\k
    call f
    lui a5,%hi(g_out)
    sw a0,%lo(g_out)(a5)
    lw ra,12(sp)
    addi sp,sp,16
    ret
    .size \name, .-\name
    .endm
    CALLER c1, 11
    CALLER c2, 12
    CALLER c3, 13
    CALLER c4, 14
    CALLER c5, 15
    CALLER c6, 16
    .section .bss.g_out,"aw",@nobits
    .globl g_out
g_out: .word 0
