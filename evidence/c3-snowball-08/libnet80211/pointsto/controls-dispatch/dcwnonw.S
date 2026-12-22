# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
# ctx-fix "closed_words" negative control 2: c_cwnonw (entry) stores rc1 into the registered word msg+4 at a site that
# is not a census writer. A function stored there by a non-writer is never filtered, so rc1 must stay leaky (ext).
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
        .globl c_cwnonw
        FN c_cwnonw
        lui t1,%hi(g_msgp)
        lw a0,%lo(g_msgp)(t1)
        lui t1,%hi(rc1)
        addi t1,t1,%lo(rc1)
        sw t1,4(a0)
        ret
        .size c_cwnonw, .-c_cwnonw
