# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
# review 96: --ptr-ne-refine must not refine with a heap (T) atom. Two allocations of the same type (node,
# --alloc node=372:1008) are one abstract atom ('T', node, 0) but two addresses. node1 field 0 = &g_obj. p is
# node2 or &g_dummy (by sel); on the edge p != node1, p may still be node2, whose field 0 abstractly holds &g_obj;
# the value loaded through p is stored through the untracked a1, so g_obj must escape (store-through-untracked).
        .option nopic
        .section .text.pn96,"ax",@progbits
        .globl pn96
        .type pn96,@function
pn96:
        addi sp,sp,-16
        sw ra,12(sp)
        sw s0,8(sp)
        sw s1,4(sp)
        sw s2,0(sp)
        mv s2,a1
        mv s1,a0
        lui a5,%hi(g_osi_funcs_p)
        lw a5,%lo(g_osi_funcs_p)(a5)
        lw a5,372(a5)
        li a0,1008
        jalr a5
        beqz a0,9f
        mv s0,a0
        lui a4,%hi(g_obj)
        addi a4,a4,%lo(g_obj)
        sw a4,0(s0)
        lui a5,%hi(g_osi_funcs_p)
        lw a5,%lo(g_osi_funcs_p)(a5)
        lw a5,372(a5)
        li a0,1008
        jalr a5
        beqz a0,9f
        beqz s1,1f
        lui a0,%hi(g_dummy)
        addi a0,a0,%lo(g_dummy)
1:      beq a0,s0,9f
        lw a5,0(a0)
        sw a5,0(s2)
9:      lw s2,0(sp)
        lw s1,4(sp)
        lw s0,8(sp)
        lw ra,12(sp)
        addi sp,sp,16
        li a0,0
        ret
        .size pn96, .-pn96
        .section .bss.g_obj,"aw",@nobits
        .globl g_obj
g_obj:  .zero 64
        .section .bss.g_dummy,"aw",@nobits
        .globl g_dummy
g_dummy: .zero 64
