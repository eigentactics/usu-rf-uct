# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
# --scalar-objects controls (controls-stack.sh; sobj_ctl.json declares g_cfg [4, 300) pointer-free, writer cfg_set).
# The ieee80211_assoc_req_construct+0x24a shape: cfgcopy copies len = g_cfg[4] (a byte) bytes from g_cfg+8 into an
# untracked destination. g_cfg+400 (outside the range) holds a node. CASE=1: with the claim (and --index for the
# length's range) the copy carries no pointer. CASE=2: evil also stores the node at g_cfg+16 (an unlisted writer):
# the claim is void and the node escapes. CASE=3: an unlisted write through a base that may be g_cfg or a node: listed
# (aliased), the claim stays applied.
        .option nopic
        .macro OSI slot
        lui a5,%hi(g_osi_funcs_p)
        lw a5,%lo(g_osi_funcs_p)(a5)
        lw a5,\slot(a5)
        jalr a5
        .endm
        .macro FN name
        .section .text.\name,"ax",@progbits
        .globl \name
        .type \name,@function
\name:
        .endm
FN cfg_set                      # (len, v): g_cfg[4] = len; g_cfg.word[8] = v (scalars)
        lui a5,%hi(g_cfg)
        addi a5,a5,%lo(g_cfg)
        sb a0,4(a5)
        sw a1,8(a5)
        li a0,0
        ret
        .size cfg_set, .-cfg_set
FN cfg_init                     # g_cfg.word[400] = new node
        addi sp,sp,-16
        sw ra,12(sp)
        li a0,1008
        OSI 372
        lui a5,%hi(g_cfg)
        addi a5,a5,%lo(g_cfg)
        sw a0,400(a5)
        .if CASE == 2
        sw a0,16(a5)            # evil: a pointer inside the declared range, from an unlisted function
        .endif
        .if CASE == 3
        beqz a0,1f
        mv a5,a0                # the base is g_cfg on one path and the node on the other (points-to aliasing)
1:      sw zero,16(a5)          # an unlisted write through a base that may be g_cfg: listed for review, not void
        .endif
        li a0,0
        lw ra,12(sp)
        addi sp,sp,16
        ret
        .size cfg_init, .-cfg_init
FN cfgcopy                      # (dst): memcpy(dst, g_cfg + 8, g_cfg[4])
        addi sp,sp,-16
        sw ra,12(sp)
        lui a1,%hi(g_cfg)
        addi a1,a1,%lo(g_cfg)
        lbu a2,4(a1)
        addi a1,a1,8
        call memcpy
        li a0,0
        lw ra,12(sp)
        addi sp,sp,16
        ret
        .size cfgcopy, .-cfgcopy
        .section .bss.g_cfg,"aw",@nobits
        .globl g_cfg
g_cfg:  .zero 512
