# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
# review 88 controls for --range-copies-heap. hc_init puts a node in g_src. hc_add allocates a 16-byte element
# (type elem), clears it, copies bytes of g_src into it and links it into g_head. hc_use loads one word of the element
# and writes node+40 through it (a writer iff the loaded word may hold the node).
#   CASE=1: memcpy 6 bytes to elem+6; load the aligned word at +4 (bytes 4..7 overlap 6..7): writer expected.
#           Catches a rule that writes keys o..o+n-1 without the o-3 lower pad.
#   CASE=2: strcpy (no length argument) to elem+4 with a stale a2 = 2; load the word at +8: writer expected
#           (strcpy's length is strlen(src)+1, not a2). Catches a rule that takes a2 as the length of every kind-copy.
#   CASE=3: as 2 with memcpy and a2 = 2 (the bound is real): no writer at +8 (positive control for 2).
#   CASE=4: an 8-byte element (SZ=8); memcpy 6 bytes to elem+4 ends at 10 > 8, outside the object; load the link
#           word +0: the size check must refuse the range rule (old smear rule): writer expected.
#   CASE=5: as 4 with SZ=12 (inside the object): no writer (positive control for 4).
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
        sw a0,%lo(g_src+4)(a5)
        sw a0,%lo(g_src+8)(a5)
        li a0,0
        lw ra,12(sp)
        addi sp,sp,16
        ret
        .size hc_init, .-hc_init
        .section .text.hc_add,"ax",@progbits
        .globl hc_add
        .type hc_add,@function
hc_add:
        addi sp,sp,-16
        sw ra,12(sp)
        sw s0,8(sp)
        li a0,SZ
        OSI 372
        beqz a0,1f
        mv s0,a0
        sw zero,0(s0)
        sw zero,4(s0)
        .if SZ >= 12
        sw zero,8(s0)
        .endif
        lui a1,%hi(g_src)
        addi a1,a1,%lo(g_src)
        .if CASE == 1
        li a2,6
        addi a0,s0,6
        call memcpy
        .elseif CASE == 2
        li a2,2
        addi a0,s0,4
        call strcpy
        .elseif CASE == 3
        li a2,2
        addi a0,s0,4
        call memcpy
        .else
        li a2,6
        addi a0,s0,4
        call memcpy
        .endif
        lui a5,%hi(g_head)
        sw s0,%lo(g_head)(a5)
1:      li a0,0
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
        .if CASE == 1
        lw a5,4(a5)
        .elseif CASE >= 4
        lw a5,0(a5)
        .else
        lw a5,8(a5)
        .endif
        beqz a5,1f
        sw zero,40(a5)
1:      li a0,0
        ret
        .size hc_use, .-hc_use
        .section .bss.g_src,"aw",@nobits
g_src:  .zero 12
        .section .bss.g_head,"aw",@nobits
g_head: .zero 4
