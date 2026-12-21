# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
# Injected interior-pointer control for the node lemma (n80-pt-node). Assembled and added to the real
# libnet80211 + libpp member set. Every node it reaches comes from the retail cnx_node_search
# (a real node lookup), so the analysis must carry the node atom through retail code first.
# Expected: WRITE lines for node+0 in inj_glob_w (through a global interior pointer, -50) and
# inj_param_w (through a parameter interior pointer, -171), and none in inj_neg (writes node+8).
        .option nopic
        .section .bss.g_inj,"aw",@nobits
g_inj:  .space 4
        .section .text.inj_src,"ax",@progbits
        .globl inj_src
        .type inj_src,@function
inj_src:
        addi sp,sp,-16
        sw ra,12(sp)
        call cnx_node_search
        addi a5,a0,50
        lui a4,%hi(g_inj)
        sw a5,%lo(g_inj)(a4)
        addi a0,a0,171
        call inj_param_w
        lw ra,12(sp)
        addi sp,sp,16
        ret
        .size inj_src, .-inj_src
        .section .text.inj_glob_w,"ax",@progbits
        .globl inj_glob_w
        .type inj_glob_w,@function
inj_glob_w:
        lui a5,%hi(g_inj)
        lw a5,%lo(g_inj)(a5)
        sw zero,-50(a5)
        ret
        .size inj_glob_w, .-inj_glob_w
        .section .text.inj_param_w,"ax",@progbits
        .type inj_param_w,@function
inj_param_w:
        sb zero,-171(a0)
        ret
        .size inj_param_w, .-inj_param_w
        .section .text.inj_neg,"ax",@progbits
        .globl inj_neg
        .type inj_neg,@function
inj_neg:
        lui a5,%hi(g_inj)
        lw a5,%lo(g_inj)(a5)
        sw zero,-42(a5)
        ret
        .size inj_neg, .-inj_neg
