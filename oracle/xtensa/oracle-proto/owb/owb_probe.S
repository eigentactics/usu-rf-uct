/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
 */
/* PS.OWB after window exceptions.  Each probe is entered by call8 with a2 = out.
 *   owb_over:   recurse with call8 until the register file wraps (overflow), read PS at the bottom
 *   owb_under:  same recursion, read PS back at the top after the returns underflowed
 *   owb_alloca: spill the caller through a deep chain, then movsp (alloca), read PS after it */
    .text
    .literal_position
    .align 4
    .global owb_dive
owb_dive:                       /* a2 = depth, a3 = out; at depth 0 store PS to out[0] */
    entry   a1, 32
    bnez    a2, 1f
    rsr.ps  a4
    s32i    a4, a3, 0
    rsr.windowbase a4
    s32i    a4, a3, 4
    retw
1:  addi    a10, a2, -1
    mov     a11, a3
    call8   owb_dive
    retw

    .align 4
    .global owb_over
owb_over:
    entry   a1, 32
    movi    a10, 12
    mov     a11, a2
    call8   owb_dive
    retw

    .align 4
    .global owb_under
owb_under:
    entry   a1, 32
    movi    a10, 12
    mov     a11, a2
    call8   owb_dive
    rsr.ps  a4
    s32i    a4, a2, 8
    rsr.windowbase a4
    s32i    a4, a2, 12
    retw

    .align 4
    .global owb_alloca
owb_alloca:                     /* A */
    entry   a1, 48
    mov     a10, a2
    call8   owb_b
    retw
    .align 4
owb_b:                          /* B: spill A, then movsp */
    entry   a1, 48
    movi    a10, 12
    addi    a11, a2, 32
    call8   owb_dive
    addi    a3, a1, -64
    movsp   a1, a3
    rsr.ps  a4
    s32i    a4, a2, 16
    rsr.windowbase a4
    s32i    a4, a2, 20
    retw
