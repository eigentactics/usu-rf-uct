# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
# phyparam_summaries.py controls (check_summaries.sh; --defsym NOINSTALL=1 / MISS=1 build the mutations). Each c_* root passes phy_param + K to a callee
# by a different channel; the expected verdict is in the comment. phy_param here is a local object,
# so the assembler emits section-symbol relocations (.data + addend): the anchor path is exercised.
        .option nopic
        .section .data.phy_param,"aw",@progbits
        .type phy_param,@object
phy_param:
        .zero 844
        .size phy_param, 844
        .section .bss.g_phyFuns,"aw",@nobits
        .globl g_phyFuns
        .type g_phyFuns,@object
g_phyFuns:
        .zero 4
        .size g_phyFuns, 4
        .section .bss.c_sink,"aw",@nobits
        .type c_sink,@object
c_sink:
        .zero 4
        .size c_sink, 4

        .macro FUNC name
        .section .text.\name,"ax",@progbits
        .globl \name
        .type \name,@function
\name:
        .endm

# table install: slot 700 <- w_230 (the census must learn it from this store)
FUNC c_install
.ifdef NOINSTALL                # mutation M1: no table install, so slot 700 has no known content
        ret
.endif
        lui a5,%hi(g_phyFuns)
        lw a5,%lo(g_phyFuns)(a5)
        lui a3,%hi(w_230)
        addi a3,a3,%lo(w_230)
        sw a3,700(a5)
        lui a3,%hi(w_none)
        addi a3,a3,%lo(w_none)
        sw a3,704(a5)
        ret
        .size c_install, .-c_install

# HIT store 230: indirect call through table slot 700 with a0 = P+200; w_230 writes 30(a0)
FUNC c_indirect
        addi sp,sp,-16
        sw ra,12(sp)
        lui a0,%hi(phy_param+200)
        addi a0,a0,%lo(phy_param+200)
        lui a5,%hi(g_phyFuns)
        lw a5,%lo(g_phyFuns)(a5)
        lw a5,700(a5)
        jalr a5
        lw ra,12(sp)
        addi sp,sp,16
        ret
        .size c_indirect, .-c_indirect

# no hit: slot 704 (w_none) writes 31(a0) with a0 = P+200 -> byte 231
FUNC c_indirect_miss
        addi sp,sp,-16
        sw ra,12(sp)
        lui a0,%hi(phy_param+200)
        addi a0,a0,%lo(phy_param+200)
        lui a5,%hi(g_phyFuns)
        lw a5,%lo(g_phyFuns)(a5)
        lw a5,704(a5)
        jalr a5
        lw ra,12(sp)
        addi sp,sp,16
        ret
        .size c_indirect_miss, .-c_indirect_miss

# HIT store 239: P+200 spilled to the caller's frame, a pointer to the slot passed; w_deref loads it and writes 39
FUNC c_spill
        addi sp,sp,-32
        sw ra,28(sp)
        lui a5,%hi(phy_param+200)
        addi a5,a5,%lo(phy_param+200)
        sw a5,8(sp)
        addi a0,sp,8
        call w_deref
        lw ra,28(sp)
        addi sp,sp,32
        ret
        .size c_spill, .-c_spill

# HIT store 230: P+200 as the ninth argument (outgoing stack slot 0); w_stackarg loads 0(sp) and writes 30
FUNC c_stackarg
        addi sp,sp,-32
        sw ra,28(sp)
        lui a5,%hi(phy_param+200)
        addi a5,a5,%lo(phy_param+200)
        sw a5,0(sp)
        call w_stackarg
        lw ra,28(sp)
        addi sp,sp,32
        ret
        .size c_stackarg, .-c_stackarg

# HIT retain: w_retain stores its argument to the global c_sink
FUNC c_retain
        lui a0,%hi(phy_param)
        addi a0,a0,%lo(phy_param)
        tail w_retain
        .size c_retain, .-c_retain

# HIT store 239: the callee returns its argument + 9 and the caller writes through the result
FUNC c_return
        addi sp,sp,-16
        sw ra,12(sp)
        lui a0,%hi(phy_param+230)
        addi a0,a0,%lo(phy_param+230)
        call w_plus9
        sb zero,0(a0)
        lw ra,12(sp)
        addi sp,sp,16
        ret
        .size c_return, .-c_return

# HIT open: P passed to an unresolved indirect call (pointer loaded from untracked memory)
FUNC c_open
        lui a0,%hi(phy_param)
        addi a0,a0,%lo(phy_param)
        lui a5,%hi(c_sink)
        lw a5,%lo(c_sink)(a5)
        jr a5
        .size c_open, .-c_open

# HIT retain: the address of phy_param stored into phy_param itself (premise: it holds no pointer)
FUNC c_selfstore
        lui a5,%hi(phy_param)
        addi a5,a5,%lo(phy_param)
        sw a5,0(a5)
        ret
        .size c_selfstore, .-c_selfstore

# HIT store 230: no pointer passed, the callee materialises P+230 and returns it; the caller writes
FUNC c_retcall
        addi sp,sp,-16
        sw ra,12(sp)
        call w_mk
        sb zero,0(a0)
        lw ra,12(sp)
        addi sp,sp,16
        ret
        .size c_retcall, .-c_retcall

FUNC w_mk
        lui a0,%hi(phy_param+230)
        addi a0,a0,%lo(phy_param+230)
        ret
        .size w_mk, .-w_mk

FUNC w_230
.ifdef MISS                     # mutation M2: the callee writes byte 229, not 230
        sb zero,29(a0)
.else
        sb zero,30(a0)
.endif
        ret
        .size w_230, .-w_230
FUNC w_none
        sb zero,31(a0)
        ret
        .size w_none, .-w_none
FUNC w_deref
        lw a5,0(a0)
        sb zero,39(a5)
        ret
        .size w_deref, .-w_deref
FUNC w_stackarg
        lw a5,0(sp)
        sb zero,30(a5)
        ret
        .size w_stackarg, .-w_stackarg
FUNC w_retain
        lui a5,%hi(c_sink)
        sw a0,%lo(c_sink)(a5)
        ret
        .size w_retain, .-w_retain
FUNC w_plus9
        addi a0,a0,9
        ret
        .size w_plus9, .-w_plus9
