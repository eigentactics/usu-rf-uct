/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
 */
/* Window-behaviour probes run identically on silicon (main.c) and the emulators (../../run_si_probes.py).
 *
 * run_probe(depth, out, region): out[0] = own sp, out[1] = mixed(depth); then fills
 * [sp - region, sp) with a pattern, makes every physical register deterministic with a call12
 * sweep 16 deep, runs the mixed call4/call12/call8 recursion (all six window vectors), and
 * finally copies [sp - region, sp) to out[2..] before returning.  Spilled dead registers land in
 * that region, so a model that leaves different values in a spilled frame's a0 (the OF8/OF12
 * scratch question) produces different bytes there.  Callers must mask interrupts and, on
 * silicon, call xthal_window_spill() first, so that only the caller's frame is live.
 *
 * alloca_probe(out): A, with markers in a4..a7, calls B.  B spills A through a deep call chain,
 * records relative WindowStart, then runs movsp (the alloca exception on silicon: IDF's
 * _xt_alloca_exc reloads A), records relative WindowStart again and returns.  A then stores its
 * a4..a7, a1 and a0.
 */
    .text
    .literal_position

    .align  4
    .global sweep
sweep:
    entry   a1, 48
    addmi   a3, a2, 0x300               /* a0..a3 and a4..a11 of every window get known values */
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
    call12  sweep
1:  retw

    .align  4
    .global mixed_si
mixed_si:
    entry   a1, 32
    movi    a3, 0x123
    mov     a6, a2
    call4   f4_si
    add     a2, a6, a3
    retw

    .align  4
f4_si:
    entry   a1, 48
    movi    a3, 0x44
    bnez    a2, 1f
    movi    a2, 1
    retw
1:  addi    a14, a2, -1
    call12  f12_si
    addx2   a2, a14, a14
    add     a2, a2, a3
    retw

    .align  4
f12_si:
    entry   a1, 32
    movi    a3, 0x212
    bnez    a2, 1f
    movi    a2, 2
    retw
1:  addi    a10, a2, -1
    call8   f8_si
    addx4   a2, a10, a10
    add     a2, a2, a3
    retw

    .align  4
f8_si:
    entry   a1, 32
    movi    a3, 0x88
    bnez    a2, 1f
    movi    a2, 3
    retw
1:  addi    a6, a2, -1
    call4   f4_si
    addx8   a2, a6, a6
    add     a2, a2, a3
    retw

    .align  4
    .global run_probe
run_probe:                          /* a2 = depth, a3 = out, a4 = region bytes (multiple of 16) */
    entry   a1, 48
    s32i    a1, a3, 0
    sub     a5, a1, a4              /* fill [sp - region, sp) */
    movi    a6, 0x5a5a
    slli    a7, a6, 16
    or      a6, a6, a7
1:  s32i    a6, a5, 0
    addi    a5, a5, 4
    bltu    a5, a1, 1b
    movi    a14, 16
    call12  sweep
    mov     a10, a2
    call8   mixed_si
    s32i    a10, a3, 4
    sub     a5, a1, a4              /* copy [sp - region, sp) to out + 8 */
    addi    a6, a3, 8
2:  l32i    a7, a5, 0
    s32i    a7, a6, 0
    addi    a5, a5, 4
    addi    a6, a6, 4
    bltu    a5, a1, 2b
    retw

    .align  4
    .global alloca_probe
alloca_probe:                       /* A: a2 = out */
    entry   a1, 48
    movi    a4, 0x444
    movi    a5, 0x555
    movi    a6, 0x666
    movi    a7, 0x777
    mov     a10, a2
    call8   alloca_b
    s32i    a4, a2, 8
    s32i    a5, a2, 12
    s32i    a6, a2, 16
    s32i    a7, a2, 20
    s32i    a1, a2, 24
    s32i    a0, a2, 28
    retw

    .align  4
alloca_b:                           /* B: a2 = out; 48 bytes because it makes a call12 (extra save area) */
    entry   a1, 48
    movi    a14, 16
    call12  sweep                   /* wraps the register file: A is spilled */
    rsr.windowstart a4
    rsr.windowbase a5
    slli    a6, a4, 16
    or      a6, a6, a4
    ssr     a5
    srl     a6, a6
    extui   a6, a6, 0, 16
    s32i    a6, a2, 0               /* WindowStart relative to B before movsp */
    addi    a3, a1, -64
    movsp   a1, a3                  /* alloca: A's frame is not live */
    rsr.windowstart a4
    rsr.windowbase a5
    slli    a6, a4, 16
    or      a6, a6, a4
    ssr     a5
    srl     a6, a6
    extui   a6, a6, 0, 16
    s32i    a6, a2, 4               /* ... and after */
    retw

/* 16 known bytes in IRAM (instruction bus, executable section, never executed): the unaligned
 * and sub-word IRAM probes load from here.  Memory protection stays at the IDF default, which
 * allows instruction-bus reads of IRAM text, as retail code would see it. */
    .section .iram1.xv_iram, "ax"
    .align  4
    .global xv_iram_pattern
xv_iram_pattern:
    .byte   0x10, 0x11, 0x12, 0x13, 0x14, 0x15, 0x16, 0x17, 0x18, 0x19, 0x1a, 0x1b, 0x1c, 0x1d, 0x1e, 0x1f
