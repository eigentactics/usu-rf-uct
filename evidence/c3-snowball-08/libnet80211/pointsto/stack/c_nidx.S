# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
# pt-getie --null-index controls (controls-retm.sh; the cnx_node_alloc+0x6c shape). g_vp holds &g_tab (rset) or 0
# (rclear). nput loads g_vp, adds a scaled index and stores &g_obj there. The NULL part of the base plus the index:
#   CASE=1: index (a0 & 7) << 2, at most 28: below 0x1000, a no-access address: g_obj does not escape with the option;
#   CASE=2: index a0 << 2, unbounded: X, g_obj escapes either way;
#   CASE=3: index (a0 & 0x7ff) << 2, up to 0x1ffc: past the no-access page, X, g_obj escapes either way;
#   CASE=4: as CASE=1, but rclear stores an unknown scalar (an external's result) instead of 0: X plus the index is
#           not NULL plus the index, so g_obj escapes either way.
        .option nopic
        .section .text.rset,"ax",@progbits
        .globl rset
        .type rset,@function
rset:
        lui a5,%hi(g_vp)
        lui a4,%hi(g_tab)
        addi a4,a4,%lo(g_tab)
        sw a4,%lo(g_vp)(a5)
        ret
        .size rset, .-rset
        .section .text.rclear,"ax",@progbits
        .globl rclear
        .type rclear,@function
rclear:
        .if CASE == 4
        addi sp,sp,-16
        sw ra,12(sp)
        call ext_get
        lui a5,%hi(g_vp)
        sw a0,%lo(g_vp)(a5)
        lw ra,12(sp)
        addi sp,sp,16
        .else
        lui a5,%hi(g_vp)
        sw zero,%lo(g_vp)(a5)
        .endif
        ret
        .size rclear, .-rclear
        .section .text.nput,"ax",@progbits
        .globl nput
        .type nput,@function
nput:
        lui a5,%hi(g_vp)
        lw a5,%lo(g_vp)(a5)
        .if CASE == 1 || CASE == 4
        andi a0,a0,7
        .elseif CASE == 3
        andi a0,a0,0x7ff
        .endif
        slli a0,a0,2
        add a5,a5,a0
        lui a4,%hi(g_obj)
        addi a4,a4,%lo(g_obj)
        sw a4,0(a5)
        ret
        .size nput, .-nput
        .section .bss.g_vp,"aw",@nobits
        .globl g_vp
g_vp:   .zero 4
        .section .bss.g_tab,"aw",@nobits
        .globl g_tab
g_tab:  .zero 64
        .section .bss.g_obj,"aw",@nobits
        .globl g_obj
g_obj:  .zero 16
