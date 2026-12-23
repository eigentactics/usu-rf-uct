# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
# --range-copies-heap controls (controls-stack.sh), the MAC-list element shape. hc_init puts a node in g_src.
# hc_add allocates a 12-byte element (type elem), clears its link word (+0), copies 6 bytes of g_src into
# elem+4 (the MAC) and links the element into g_head. hc_use loads the element from g_head, loads one word of it
# and writes node+40 through that word:
#   CASE=1: the link word (+0). The copy does not cover it: a writer only if the copy smears the element.
#   CASE=2: the word at +4. The copy covers it: a writer with or without the option.
#   CASE=3: the word at +8. The copy covers bytes 8..9: a writer with or without the option.
#   CASE=4: the link word, but the copy length is the caller's a0 (unbounded): the copy smears, a writer.
        .option nopic
        .macro OSI slot
        lui a5,%hi(g_osi_funcs_p)
        lw a5,%lo(g_osi_funcs_p)(a5)
        lw a5,\slot(a5)
        jalr a5
        .endm
        .section .text.hc_init,"ax",@progbits
        .globl hc_init
        .type hc_init,@function
hc_init:
        addi sp,sp,-16
        sw ra,12(sp)
        li a0,1008
        OSI 372
        lui a5,%hi(g_src)
        sw a0,%lo(g_src)(a5)
        li a0,0
        lw ra,12(sp)
        addi sp,sp,16
        ret
        .size hc_init, .-hc_init
        .section .text.hc_add,"ax",@progbits
        .globl hc_add
        .type hc_add,@function
hc_add:                         # (n)
        addi sp,sp,-16
        sw ra,12(sp)
        sw s0,8(sp)
        sw s1,4(sp)
        mv s1,a0
        li a0,12
        OSI 372
        beqz a0,1f
        mv s0,a0
        sw zero,0(s0)
        .if CASE == 4
        mv a2,s1                # unbounded
        .else
        li a2,6
        .endif
        lui a1,%hi(g_src)
        addi a1,a1,%lo(g_src)
        addi a0,s0,4
        call memcpy
        lui a5,%hi(g_head)
        sw s0,%lo(g_head)(a5)
1:      li a0,0
        lw s1,4(sp)
        lw s0,8(sp)
        lw ra,12(sp)
        addi sp,sp,16
        ret
        .size hc_add, .-hc_add
        .section .text.hc_use,"ax",@progbits
        .globl hc_use
        .type hc_use,@function
hc_use:
        lui a5,%hi(g_head)
        lw a5,%lo(g_head)(a5)
        beqz a5,1f
        .if CASE == 2
        lw a5,4(a5)
        .elseif CASE == 3
        lw a5,8(a5)
        .else
        lw a5,0(a5)
        .endif
        beqz a5,1f
        sw zero,40(a5)          # a node+40 writer only if the loaded word may hold the node
1:      li a0,0
        ret
        .size hc_use, .-hc_use
        .section .bss.g_src,"aw",@nobits
g_src:  .zero 8
        .section .bss.g_head,"aw",@nobits
g_head: .zero 4
