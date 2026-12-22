# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
# Aliased stores into pointer-free objects (controls-stack.sh; the ieee80211_encap_esfbuf+0x2de shape). g_cfg (declared
# pointer-free in sobj_ctl.json) and the string literal .LC0 both escape (handed to ext_sink). alias_st stores a node
# pointer through a base that is g_cfg+16 or the string or a second node (points-to aliasing): without the claims the
# node escapes as global content; with --scalar-objects/--scalar-rodata-strings it does not. CASE=2: an exact store
# into the string through a string-only base voids the string claim.
        .option nopic
        .macro OSI slot
        lui a5,%hi(g_osi_funcs_p)
        lw a5,%lo(g_osi_funcs_p)(a5)
        lw a5,\slot(a5)
        jalr a5
        .endm
        .section .rodata.str1.1,"aMS",@progbits,1
.LC0:   .string "hello"
        .section .text.alias_st,"ax",@progbits
        .globl alias_st
        .type alias_st,@function
alias_st:                       # (sel)
        addi sp,sp,-16
        sw ra,12(sp)
        sw s0,8(sp)
        sw s1,4(sp)
        mv s1,a0
        lui a0,%hi(g_cfg)
        addi a0,a0,%lo(g_cfg)
        call ext_sink
        lui a0,%hi(.LC0)
        addi a0,a0,%lo(.LC0)
        call ext_sink
        li a0,1008
        OSI 372                 # the node to store
        mv s0,a0
        li a0,1008
        OSI 372                 # a second node: one of the base's possibilities
        mv a5,a0
        beqz s1,1f
        lui a5,%hi(g_cfg+16)
        addi a5,a5,%lo(g_cfg+16)
        li a4,1
        bne s1,a4,1f
        lui a5,%hi(.LC0)
        addi a5,a5,%lo(.LC0)
1:      sw s0,0(a5)             # aliased: g_cfg+16, the string or the second node
        .if CASE == 2
        lui a5,%hi(.LC0)
        addi a5,a5,%lo(.LC0)
        sw zero,0(a5)           # an exact store into the string through a string-only base
        .endif
        li a0,0
        lw s1,4(sp)
        lw s0,8(sp)
        lw ra,12(sp)
        addi sp,sp,16
        ret
        .size alias_st, .-alias_st
        .section .bss.g_cfg,"aw",@nobits
        .globl g_cfg
g_cfg:  .zero 512
