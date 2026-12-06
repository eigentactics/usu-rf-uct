/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
 */
/*
 * Exception vectors for the Unicorn engine, at the ESP32-S3 vector offsets.  The engine enters
 * this code exactly as the chip enters its vectors, so window overflow, window underflow and
 * the alloca exception run the same instructions as on a board; nothing here is emulated in
 * Python.  ucxt.py maps the page at VECBASE and hooks only `_uxt_unhandled`.
 *
 *   0x000 .. 0x17f  _WindowOverflow4/8/12, _WindowUnderflow4/8/12: the canonical handlers of
 *                   the Xtensa ISA reference manual, byte-identical to the ESP32-S3 mask ROM's
 *                   and to ESP-IDF's.
 *   0x050           _xt_alloca_exc, in the gap after _WindowUnderflow4, where ESP-IDF puts it.
 *                   movsp raises Alloca when the caller's frame has been spilled; this rotates
 *                   back to the caller's window and falls into the matching underflow handler,
 *                   whose rfwu returns to the movsp.
 *   0x300, 0x3c0    kernel and double exception vectors: nothing here handles those.
 *   0x340           _UserExceptionVector, then the head of ESP-IDF's _xt_user_exc dispatch.
 *   0x400           _uxt_unhandled: a general exception this file has no handler for.  The
 *                   engine only delivers the causes ucxt.py asked for (Alloca), so reaching it
 *                   means a harness mistake; ucxt.py reports it as a fault.
 *
 * _xt_alloca_exc, _UserExceptionVector and the dispatch instructions are taken from ESP-IDF
 * v6.1.1 components/xtensa/xtensa_vectors.S; test_handlers.py compares the assembled bytes
 * with an ESP-IDF application image and with the mask ROM.  That file's notice:
 *
 *   Copyright (c) 2015-2019 Cadence Design Systems, Inc.
 *
 *   Permission is hereby granted, free of charge, to any person obtaining a copy of this
 *   software and associated documentation files (the "Software"), to deal in the Software
 *   without restriction, including without limitation the rights to use, copy, modify, merge,
 *   publish, distribute, sublicense, and/or sell copies of the Software, and to permit persons
 *   to whom the Software is furnished to do so, subject to the following conditions:
 *
 *   The above copyright notice and this permission notice shall be included in all copies or
 *   substantial portions of the Software.
 *
 *   THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR IMPLIED,
 *   INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY, FITNESS FOR A PARTICULAR
 *   PURPOSE AND NONINFRINGEMENT.  IN NO EVENT SHALL THE AUTHORS OR COPYRIGHT HOLDERS BE LIABLE
 *   FOR ANY CLAIM, DAMAGES OR OTHER LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR
 *   OTHERWISE, ARISING FROM, OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER
 *   DEALINGS IN THE SOFTWARE.
 */
#define EXCCAUSE_SYSCALL            1
#define EXCCAUSE_LEVEL1INTERRUPT    4
#define EXCCAUSE_ALLOCA             5
#define EXCCAUSE_CP0_DISABLED       32
#define PS_OWB_SHIFT                8
#define PS_OWB_BITS                 4

    .section .WindowVectors.text, "ax"
    .begin  literal_prefix .WindowVectors
    .begin  no-transform

    .org    0x0
    .global _WindowOverflow4
_WindowOverflow4:
    s32e    a0, a5, -16
    s32e    a1, a5, -12
    s32e    a2, a5,  -8
    s32e    a3, a5,  -4
    rfwo

    .org    0x40
    .global _WindowUnderflow4
_WindowUnderflow4:
    l32e    a0, a5, -16
    l32e    a1, a5, -12
    l32e    a2, a5,  -8
    l32e    a3, a5,  -4
    rfwu

    .align  4
    .global _xt_alloca_exc
_xt_alloca_exc:
    rsr     a0, windowbase              /* grab WINDOWBASE before rotw changes it */
    rotw    -1                          /* WINDOWBASE goes to a4, new a0-a3 are scratch */
    rsr     a2, ps
    extui   a3, a2, PS_OWB_SHIFT, PS_OWB_BITS
    xor     a3, a3, a4                  /* bits changed from old to current windowbase */
    rsr     a4, excsave1                /* restore original a0 (now in a4) */
    slli    a3, a3, PS_OWB_SHIFT
    xor     a2, a2, a3                  /* flip changed bits in old window base */
    wsr     a2, ps                      /* update PS.OWB to new window base */
    rsync
    bbci.l  a4, 31, _WindowUnderflow4
    rotw    -1                          /* original a0 goes to a8 */
    bbci.l  a8, 30, _WindowUnderflow8
    rotw    -1
    j       _WindowUnderflow12

    .org    0x80
    .global _WindowOverflow8
_WindowOverflow8:
    s32e    a0, a9, -16
    l32e    a0, a1, -12
    s32e    a1, a9, -12
    s32e    a2, a9,  -8
    s32e    a3, a9,  -4
    s32e    a4, a0, -32
    s32e    a5, a0, -28
    s32e    a6, a0, -24
    s32e    a7, a0, -20
    rfwo

    .org    0xC0
    .global _WindowUnderflow8
_WindowUnderflow8:
    l32e    a0, a9, -16
    l32e    a1, a9, -12
    l32e    a2, a9,  -8
    l32e    a7, a1, -12
    l32e    a3, a9,  -4
    l32e    a4, a7, -32
    l32e    a5, a7, -28
    l32e    a6, a7, -24
    l32e    a7, a7, -20
    rfwu

    .org    0x100
    .global _WindowOverflow12
_WindowOverflow12:
    s32e    a0,  a13, -16
    l32e    a0,  a1,  -12
    s32e    a1,  a13, -12
    s32e    a2,  a13,  -8
    s32e    a3,  a13,  -4
    s32e    a4,  a0,  -48
    s32e    a5,  a0,  -44
    s32e    a6,  a0,  -40
    s32e    a7,  a0,  -36
    s32e    a8,  a0,  -32
    s32e    a9,  a0,  -28
    s32e    a10, a0,  -24
    s32e    a11, a0,  -20
    rfwo

    .org    0x140
    .global _WindowUnderflow12
_WindowUnderflow12:
    l32e    a0,  a13, -16
    l32e    a1,  a13, -12
    l32e    a2,  a13,  -8
    l32e    a11, a1,  -12
    l32e    a3,  a13,  -4
    l32e    a4,  a11, -48
    l32e    a5,  a11, -44
    l32e    a6,  a11, -40
    l32e    a7,  a11, -36
    l32e    a8,  a11, -32
    l32e    a9,  a11, -28
    l32e    a10, a11, -24
    l32e    a11, a11, -20
    rfwu

    .org    0x300
    .global _KernelExceptionVector
_KernelExceptionVector:
    j       _uxt_unhandled

    .org    0x340
    .global _UserExceptionVector
_UserExceptionVector:
    wsr     a0, excsave1                /* preserve a0 */
    call0   _xt_user_exc                /* used as a jump */

    .align  4
    .global _xt_to_alloca_exc
_xt_to_alloca_exc:
    or      a1, a1, a1                  /* what the linker leaves of ESP-IDF's long call here */
    call0   _xt_alloca_exc

    .align  4
    .global _xt_user_exc
_xt_user_exc:
    rsr     a0, exccause
    bnei    a0, EXCCAUSE_LEVEL1INTERRUPT, _xt_handle_exc
    j       _uxt_unhandled              /* ESP-IDF: j _xt_lowint1 */
_xt_handle_exc:
    bgeui   a0, EXCCAUSE_CP0_DISABLED, 1f       /* ESP-IDF: _xt_to_coproc_exc */
    beqi    a0, EXCCAUSE_ALLOCA, _xt_to_alloca_exc
    beqi    a0, EXCCAUSE_SYSCALL, 1f            /* ESP-IDF: _xt_to_syscall_exc */
1:  j       _uxt_unhandled              /* ESP-IDF: the C exception handlers, then panic */

    .org    0x3C0
    .global _DoubleExceptionVector
_DoubleExceptionVector:
    j       _uxt_unhandled

    .org    0x400
    .global _uxt_unhandled
_uxt_unhandled:
    j       _uxt_unhandled

    .org    0x480
    .end    no-transform
    .end    literal_prefix
