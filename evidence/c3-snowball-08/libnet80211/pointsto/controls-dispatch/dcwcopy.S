# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
# ctx-fix "closed_words" negative control 1: a genuine copy. c_cwcopy (entry) reads the registered word msg+4 and
# stores it into word +8 of another object, which it then publishes. That word is not a registered word, so r1
# must stay leaky (ext) even with "closed_words".
        .option nopic
        .macro OSI slot
        lui t0,%hi(g_osi_funcs_p)
        lw t0,%lo(g_osi_funcs_p)(t0)
        lw t0,\slot(t0)
        jalr t0
        .endm
        .macro FN name
        .section .text.\name,"ax",@progbits
        .type \name,@function
\name:
        .endm
        .globl c_cwcopy
        FN c_cwcopy
        addi sp,sp,-16
        sw ra,12(sp)
        sw s0,8(sp)
        lui t1,%hi(g_msgp)
        lw t1,%lo(g_msgp)(t1)
        lw s0,4(t1)
        li a0,32
        OSI 372
        sw s0,8(a0)
        lui t1,%hi(ext_hold3)
        sw a0,%lo(ext_hold3)(t1)
        lw s0,8(sp)
        lw ra,12(sp)
        addi sp,sp,16
        ret
        .size c_cwcopy, .-c_cwcopy
