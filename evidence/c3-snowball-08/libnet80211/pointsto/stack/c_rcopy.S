# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
# --range-copies controls (controls-stack.sh). rc_init puts a node in g_src. rc_copy memcpy's 4 bytes of g_src into
# g_tab+8 (CASE=1: constant length; CASE=2: a byte length, bounded only under --index), then loads the word at g_tab+40
# and writes node+40 through it. Without the option the copy smears all of g_tab and the reload is a writer; with it
# only g_tab+5..11 can hold the node. CASE=3: the copy lands on g_tab+40 itself: the reload is a writer either way.
# CASE=4: the length is the caller's a0 (unbounded): the copy smears g_tab unless --copy-bounds bounds the site.
        .option nopic
        .macro OSI slot
        lui a5,%hi(g_osi_funcs_p)
        lw a5,%lo(g_osi_funcs_p)(a5)
        lw a5,\slot(a5)
        jalr a5
        .endm
        .section .text.rc_init,"ax",@progbits
        .globl rc_init
        .type rc_init,@function
rc_init:
        addi sp,sp,-16
        sw ra,12(sp)
        li a0,1008
        OSI 372
        lui a5,%hi(g_src)
        sw a0,%lo(g_src)(a5)
        li a0,0
        lw ra,12(sp)
        addi sp,sp,16
        ret
        .size rc_init, .-rc_init
        .section .text.rc_copy,"ax",@progbits
        .globl rc_copy
        .type rc_copy,@function
rc_copy:                        # (n)
        addi sp,sp,-16
        sw ra,12(sp)
        .if CASE == 2
        zext.b a2,a0            # a byte length (0..255) ...
        andi a2,a2,7            # ... masked to 0..7
        .elseif CASE == 4
        mv a2,a0                # unbounded
        .else
        li a2,4
        .endif
        lui a0,%hi(g_tab)
        addi a0,a0,%lo(g_tab)
        .if CASE == 3
        addi a0,a0,40
        .else
        addi a0,a0,8
        .endif
        lui a1,%hi(g_src)
        addi a1,a1,%lo(g_src)
        call memcpy
        lui a5,%hi(g_tab)
        lw a5,%lo(g_tab+40)(a5)
        sw zero,40(a5)          # a node+40 writer only if g_tab+40 may hold the node
        li a0,0
        lw ra,12(sp)
        addi sp,sp,16
        ret
        .size rc_copy, .-rc_copy
        .section .bss.g_src,"aw",@nobits
g_src:  .zero 8
        .section .bss.g_tab,"aw",@nobits
g_tab:  .zero 64
