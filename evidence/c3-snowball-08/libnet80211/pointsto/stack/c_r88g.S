# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
# review 88: --range-copies (globals) with strcpy and a stale a2 = 2 into g_dst+4; reader loads g_dst+8.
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
        lui a1,%hi(g_src)
        addi a1,a1,%lo(g_src)
        lui a0,%hi(g_dst)
        addi a0,a0,%lo(g_dst+4)
        li a2,2
        .if CASE == 1
        call strcpy
        .else
        call memcpy
        .endif
        lw ra,12(sp)
        addi sp,sp,16
        ret
        .size hc_add, .-hc_add
        .section .text.hc_use,"ax",@progbits
        .globl hc_use
        .type hc_use,@function
hc_use:
        lui a5,%hi(g_dst)
        lw a5,%lo(g_dst+8)(a5)
        beqz a5,1f
        sw zero,40(a5)
1:      ret
        .size hc_use, .-hc_use
        .section .bss.g_src,"aw",@nobits
g_src:  .zero 12
        .section .bss.g_dst,"aw",@nobits
g_dst:  .zero 16
