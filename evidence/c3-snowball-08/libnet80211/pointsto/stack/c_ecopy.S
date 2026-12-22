# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
# pt-stack copy-from-global controls (controls-stack.sh). CASE=1 (--index): g_tab+0 holds a node; ecopy copies
# 6 bytes from g_tab + 16 + 6*zext.b(a0) into g_d and writes through g_d's first word: only the elements' words
# are copied, so ecopy is not a node+40 writer. CASE=2 (--fnptr): g_esc escapes (handed to ext_sink) and a node
# escapes too; gcopy copies 4 bytes of g_esc into g_d and writes through it: outside code may have stored the
# node into g_esc, so gcopy is a node+40 writer.
        .option nopic
        .macro OSI slot
        lui a5,%hi(g_osi_funcs_p)
        lw a5,%lo(g_osi_funcs_p)(a5)
        lw a5,\slot(a5)
        jalr a5
        .endm
        .section .text.einit,"ax",@progbits
        .globl einit
        .type einit,@function
einit:
        addi sp,sp,-16
        sw ra,12(sp)
        li a0,1008
        OSI 372
        .if CASE == 1
        lui a5,%hi(g_tab)
        sw a0,%lo(g_tab)(a5)    # g_tab word 0 = node
        .else
        call ext_sink           # the node escapes
        lui a0,%hi(g_esc)
        addi a0,a0,%lo(g_esc)
        call ext_sink           # g_esc escapes
        .endif
        li a0,0
        lw ra,12(sp)
        addi sp,sp,16
        ret
        .size einit, .-einit

        .section .text.ecopy,"ax",@progbits
        .globl ecopy
        .type ecopy,@function
ecopy:
        addi sp,sp,-16
        sw ra,12(sp)
        .if CASE == 1
        zext.b a0,a0
        li a5,6
        mul a0,a0,a5
        lui a1,%hi(g_tab)
        addi a1,a1,%lo(g_tab)
        add a1,a1,a0
        addi a1,a1,16
        li a2,6
        .else
        lui a1,%hi(g_esc)
        addi a1,a1,%lo(g_esc)
        li a2,4
        .endif
        lui a0,%hi(g_d)
        addi a0,a0,%lo(g_d)
        call memcpy
        lui a5,%hi(g_d)
        lw a5,%lo(g_d)(a5)
        sw zero,40(a5)          # a node+40 writer only if the copy carried a node
        li a0,0
        lw ra,12(sp)
        addi sp,sp,16
        ret
        .size ecopy, .-ecopy

        .section .bss.g_tab,"aw",@nobits
g_tab:  .zero 64
        .section .bss.g_esc,"aw",@nobits
g_esc:  .zero 16
        .section .bss.g_d,"aw",@nobits
g_d:    .zero 8
