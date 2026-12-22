# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
# --ptr-ne-refine controls (controls-stack.sh; pt-wpafuncs). The wifi_internal_ioctl_process+0x64 shape: a static
# .data table of {type, handler} pairs (3 entries, 8 bytes each; the last handler NULL) walked by a pointer that
# steps by 8 until it equals the end address (table+24); the matching handler is tail-called with a0 = &g_obj.
# h1 and h2 only return 0.
# CASE=1: with the option the bne back edge removes table+24 from the pointer, its offsets stay {0, 8, 16}, the
#         handler load reads {h1, h2, NULL} and the call resolves: g_obj does not escape. Without it the pointer's
#         offsets widen past WIDEN, the load reads the type words too, and the call is unresolved.
# CASE=2: the end register holds table+24 or table+32 (two atoms): no refinement; the call stays unresolved.
# CASE=3: the loop compares with beq/j instead of bne (the equal edge leaves): the refinement applies on the
#         not-taken edge of beq.
        .option nopic
        .section .text.h1,"ax",@progbits
        .globl h1
        .type h1,@function
h1:     li a0,0
        ret
        .size h1, .-h1
        .section .text.h2,"ax",@progbits
        .globl h2
        .type h2,@function
h2:     li a0,0
        ret
        .size h2, .-h2
        .section .text.lookup,"ax",@progbits
        .globl lookup
        .type lookup,@function
lookup:                         # (type, sel)
        lui a5,%hi(tbl)
        addi a5,a5,%lo(tbl)
        addi a2,a5,24
        .if CASE == 2
        beqz a1,1f
        addi a2,a5,32
        .endif
1:      lw a3,0(a5)
        bne a3,a0,2f
        lw a3,4(a5)
        beqz a3,2f
        lui a0,%hi(g_obj)
        addi a0,a0,%lo(g_obj)
        jr a3
2:      addi a5,a5,8
        .if CASE == 3
        beq a5,a2,3f
        j 1b
3:
        .else
        bne a5,a2,1b
        .endif
        li a0,0
        ret
        .size lookup, .-lookup
        .section .data.tbl,"aw",@progbits
        .p2align 2
tbl:    .word 1, h1, 2, h2, 3, 0
        .section .bss.g_obj,"aw",@nobits
        .globl g_obj
g_obj:  .zero 64
