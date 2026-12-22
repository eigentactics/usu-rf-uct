# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
# ptsto.py controls, set C (anchor-aware globals). g_gctl+8 is written by name, through a local
# anchor at the start of its section, and through an interior pointer; g_other+8 is not g_gctl+8.
        .option nopic
        .section .bss.g_gctl,"aw",@nobits
.LANCHOR9:
        .globl g_gctl
g_gctl: .space 64
        .section .bss.g_other,"aw",@nobits
        .globl g_other
g_other: .space 64
        .section .text.c_byname,"ax",@progbits
        .globl c_byname
        .type c_byname,@function
c_byname:                      # GWRITE g_gctl+8 (by name)
        lui a5,%hi(g_gctl)
        addi a5,a5,%lo(g_gctl)
        sw zero,8(a5)
        ret
        .size c_byname, .-c_byname
        .section .text.c_anchor,"ax",@progbits
        .globl c_anchor
        .type c_anchor,@function
c_anchor:                      # GWRITE g_gctl+8 (through the section's local anchor)
        lui a5,%hi(.LANCHOR9+8)
        sw zero,%lo(.LANCHOR9+8)(a5)
        ret
        .size c_anchor, .-c_anchor
        .section .text.c_interior,"ax",@progbits
        .globl c_interior
        .type c_interior,@function
c_interior:                    # GWRITE g_gctl+8 (interior pointer g_gctl+4, displacement 4)
        lui a5,%hi(g_gctl+4)
        addi a5,a5,%lo(g_gctl+4)
        sw zero,4(a5)
        ret
        .size c_interior, .-c_interior
        .section .text.c_other,"ax",@progbits
        .globl c_other
        .type c_other,@function
c_other:                       # no GWRITE for g_gctl
        lui a5,%hi(g_other)
        addi a5,a5,%lo(g_other)
        sw zero,8(a5)
        ret
        .size c_other, .-c_other
