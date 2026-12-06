/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
 */
/* Probes for the Unicorn adapter's own tests (test_engine.py, test_regions.py, test_handlers.py).
 * Each is entered like a body under test: by call8, `entry` first, `retw` last.  They run
 * unchanged on xtemu and on the Unicorn engine. */
    .text
    .literal_position
    .begin  no-transform

/* ---- one data access each: a2 = address, a3 = value or index; the result is returned in a2 ---- */
    .macro  PROBE name
    .align  4
    .global \name
\name:
    entry   a1, 32
    .endm

    PROBE   p_l32i
    l32i    a2, a2, 0
    retw
    PROBE   p_l32i_n
    l32i.n  a2, a2, 0
    retw
    PROBE   p_l16ui
    l16ui   a2, a2, 0
    retw
    PROBE   p_l16si
    l16si   a2, a2, 0
    retw
    PROBE   p_l8ui
    l8ui    a2, a2, 0
    retw
    PROBE   p_s32i
    s32i    a3, a2, 0
    movi    a2, 0
    retw
    PROBE   p_s32i_n
    s32i.n  a3, a2, 0
    movi    a2, 0
    retw
    PROBE   p_s16i
    s16i    a3, a2, 0
    movi    a2, 0
    retw
    PROBE   p_s8i
    s8i     a3, a2, 0
    movi    a2, 0
    retw
    PROBE   p_lsi
    lsi     f1, a2, 0
    rfr     a2, f1
    retw
    PROBE   p_ssi
    wfr     f1, a3
    ssi     f1, a2, 0
    movi    a2, 0
    retw
    PROBE   p_lsx                       /* a3 = index */
    lsx     f1, a2, a3
    rfr     a2, f1
    retw
    PROBE   p_ssx                       /* a3 = index, a4 = value */
    wfr     f1, a4
    ssx     f1, a2, a3
    movi    a2, 0
    retw
    PROBE   p_lsip
    lsip    f1, a2, 8
    rfr     a2, f1
    retw
    PROBE   p_ssip
    wfr     f1, a3
    ssip    f1, a2, 8
    movi    a2, 0
    retw
    PROBE   p_lsxp                      /* a3 = increment */
    lsxp    f1, a2, a3
    rfr     a2, f1
    retw
    PROBE   p_ssxp                      /* a3 = increment, a4 = value */
    wfr     f1, a4
    ssxp    f1, a2, a3
    movi    a2, 0
    retw
    PROBE   p_l32r                      /* an aligned word in the text section (IRAM) */
    l32r    a2, .Lliteral
    retw
    .literal .Lliteral, 0xC0DE1234

/* sum of a3 words read from a2, a2 += 4 each time: many unaligned loads when a2 is unaligned */
    PROBE   p_sum
    movi    a5, 0
1:  l32i    a4, a2, 0
    add     a5, a5, a4
    addi    a2, a2, 4
    addi    a3, a3, -1
    bnez    a3, 1b
    mov     a2, a5
    retw

/* a hook at resync_at changes WindowStart; the mov below must then take a window overflow */
    PROBE   resync
    nop
    .global resync_at
resync_at:
    mov     a5, a3
    movi    a2, 7
    retw

/* ---- alloca: A (entered by call8) calls B by call4 / call8 / call12; B spills every older
 *      frame through a call12 chain 16 deep, records WindowStart relative to itself, runs movsp
 *      (the alloca exception: A's frame is not live), records WindowStart again and returns.
 *      out[0], out[1] = relative WindowStart before and after; out[2..] = A's a3, a1, a0. ---- */
    .align  4
sweep16:
    entry   a1, 48
    addmi   a3, a2, 0x300
    addmi   a4, a2, 0x400
    addmi   a5, a2, 0x500
    addmi   a6, a2, 0x600
    addmi   a7, a2, 0x700
    addmi   a8, a2, 0x800
    addmi   a9, a2, 0x900
    addmi   a10, a2, 0xa00
    addmi   a11, a2, 0xb00
    beqz    a2, 1f
    addi    a14, a2, -1
    call12  sweep16
1:  retw

    .macro  RELATIVE_WS offset          /* out[offset / 4] = WindowStart rotated to this frame */
    rsr.windowstart a4
    rsr.windowbase a5
    slli    a6, a4, 16
    or      a6, a6, a4
    ssr     a5
    srl     a6, a6
    extui   a6, a6, 0, 16
    s32i    a6, a2, \offset
    .endm

    .align  4
alloca_b:
    entry   a1, 48
    movi    a14, 16
    call12  sweep16
    RELATIVE_WS 0
    addi    a3, a1, -64
    movsp   a1, a3
    RELATIVE_WS 4
    retw

    .macro  ALLOCA_A size, argument     /* 48 bytes: a frame that makes a call12 needs the extra save area */
    .align  4
    .global alloca_a\size
alloca_a\size:
    entry   a1, 48
    movi    a3, 0x333
    mov     \argument, a2
    call\size alloca_b
    s32i    a3, a2, 8
    s32i    a1, a2, 12
    s32i    a0, a2, 16
    retw
    .endm

    ALLOCA_A 4, a6
    ALLOCA_A 8, a10
    ALLOCA_A 12, a14

/* movsp with the caller's frame live: no exception */
    PROBE   alloca_live
    addi    a3, a1, -32
    movsp   a1, a3
    movi    a2, 0x5a
    retw

/* ---- one fault each (test_faults.py); a2 and a3 are arguments ---- */
    PROBE   f_ill
    ill
    retw
    PROBE   f_break
    break   1, 15
    retw
    PROBE   f_divide                    /* a3 = 0 */
    quou    a2, a2, a3
    retw
    PROBE   f_jump                      /* a2 = an address with nothing mapped */
    jx      a2
    PROBE   f_loop
1:  j       1b
    PROBE   f_pie                       /* an ESP32-S3 PIE instruction: neither engine models them */
    ee.zero.q q0
    retw
    PROBE   f_s32c1i                    /* the Unicorn engine has it, xtemu does not */
    wsr.scompare1 a3
    s32c1i  a3, a2, 0
    mov     a2, a3
    retw
    PROBE   f_retw_call0                /* a return address without a call size: a call0-style `ret` belongs here */
    slli    a0, a0, 2
    srli    a0, a0, 2
    retw
    PROBE   f_woe                       /* windowed calls switched off: a3 = 0 faults at retw, 1 at a callee's entry */
    rsr.ps  a4
    movi    a5, 1
    slli    a5, a5, 18
    xor     a4, a4, a5
    wsr.ps  a4
    rsync
    beqz    a3, 1f
    call8   f_ill
1:  retw
    .align  4
    .global f_entry_as                  /* entry a5, 32: the stack pointer register must be a0..a3 */
f_entry_as:
    .byte   0x36, 0x45, 0x00
    retw
    PROBE   f_underflow                 /* the caller is marked spilled and the stack pointer is garbage: retw cannot reload it */
    movi    a3, 1
    rsr.windowbase a4
    ssl     a4
    sll     a3, a3
    wsr.windowstart a3
    rsync
    movi    a1, 0x40
    retw
    PROBE   f_overflow                  /* a frame is made live just above this one, with a garbage stack pointer: the spill fails */
    rsr.windowbase a4
    addi    a4, a4, 1
    movi    a3, 3
    ssl     a4
    sll     a3, a3
    rsr.windowstart a6
    or      a3, a3, a6
    movi    a9, 0x40
    wsr.windowstart a3
    rsync
    mov     a5, a2
    retw
    PROBE   f_helper                    /* a divide helper's result read as a value */
    wfr     f0, a2
    div0.s  f1, f0
    rfr     a2, f1
    retw
    PROBE   f_divn                      /* divn.s on plain values */
    wfr     f0, a2
    wfr     f1, a2
    divn.s  f0, f1, f1
    retw
    PROBE   f_const                     /* const.s with a reserved immediate */
    const.s f0, 9
    retw

/* ---- where the two engines are known to differ (test_differences.py) ---- */
    PROBE   d_owb                       /* PS after a window overflow: a call12 chain 16 deep wraps the register file */
    movi    a10, 16
    call8   sweep16_entry
    rsr.ps  a2
    retw
    .align  4
sweep16_entry:
    entry   a1, 48
    mov     a14, a2
    call12  sweep16
    retw
    PROBE   d_ps                        /* PS with no window exception before it */
    rsr.ps  a2
    retw
    PROBE   d_ccount                    /* CCOUNT across three instructions */
    rsr.ccount a2
    nop
    nop
    rsr.ccount a3
    sub     a2, a3, a2
    retw

    .end    no-transform
