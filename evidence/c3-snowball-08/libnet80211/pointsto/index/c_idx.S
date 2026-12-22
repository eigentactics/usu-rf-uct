# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
# pt-index controls (index/controls-index.sh): calls through an indexed table of function pointers.
# g_ic2 (.data, 64 bytes): +8..+23 is a table of 4 function pointers (f_k0, f_k1, f_k0, f_k1); every other word
# is non-zero data without a relocation, which the model reads as X (also under --channels, where zero data reads NULL). The negative controls use g_neg and f_byte uses g_byte, copies of g_ic2. A call whose target may be one of those other words is unresolved, and the node
# it passes escapes there (indirect-unresolved). f_k0/f_k1 write node+0.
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
        .macro PRO                     # s0 = a fresh node (or return), s1 = the incoming a0
        addi sp,sp,-16
        sw ra,12(sp)
        sw s0,8(sp)
        sw s1,4(sp)
        mv s1,a0
        li a0,1008
        OSI 372
        mv s0,a0
        beqz a0,9f
        .endm
        .macro CALLTAB disp, tab=g_ic2 # call tab[(s1 + disp) * 4] with the node
        addi a5,s1,\disp
        slli a5,a5,2
        lui a4,%hi(\tab)
        addi a4,a4,%lo(\tab)
        add a5,a5,a4
        lw a5,0(a5)
        mv a0,s0
        jalr a5
        .endm
        .macro EPI
9:      lw s1,4(sp)
        lw s0,8(sp)
        lw ra,12(sp)
        addi sp,sp,16
        ret
        .endm

        .section .text.f_k0,"ax",@progbits
        .type f_k0,@function
f_k0:   sw zero,0(a0)
        ret
        .size f_k0, .-f_k0
        .section .text.f_k1,"ax",@progbits
        .type f_k1,@function
f_k1:   sw zero,0(a0)
        ret
        .size f_k1, .-f_k1

FN f_guard                      # POSITIVE: index <= 3 (bounds check), table element 0..3: resolved
        PRO
        li a5,3
        bltu a5,s1,9f
        CALLTAB 2
        EPI
        .size f_guard, .-f_guard

FN f_wrong                      # NEGATIVE (injected wrong index): same guard, base off by 3 elements: reads +20..+32
        PRO
        li a5,3
        bltu a5,s1,9f
        CALLTAB 5, g_neg
        EPI
        .size f_wrong, .-f_wrong

FN f_inverted                   # NEGATIVE: the bounds check is inverted (the call runs when index >= 3)
        PRO
        li a5,3
        bltu s1,a5,9f
        CALLTAB 2, g_neg
        EPI
        .size f_inverted, .-f_inverted

FN f_mask3                      # POSITIVE: index masked to 0..3
        PRO
        andi s1,s1,3
        CALLTAB 2
        EPI
        .size f_mask3, .-f_mask3

FN f_mask7                      # NEGATIVE: index masked to 0..7 runs past the table (+8..+36)
        PRO
        andi s1,s1,7
        CALLTAB 2, g_neg
        EPI
        .size f_mask7, .-f_mask7

FN f_byte                       # index is a byte (0..255): past the object; only A-TIDX keeps it in the table
        PRO
        lbu s1,0(s1)
        CALLTAB 2, g_byte
        EPI
        .size f_byte, .-f_byte

FN f_loop                       # POSITIVE: for (i = 0; i < 4; i++) g_ic2[2 + i](node)
        PRO
        li s1,0
1:      li a5,4
        bgeu s1,a5,9f
        slli a5,s1,2
        lui a4,%hi(g_ic2+8)
        addi a4,a4,%lo(g_ic2+8)
        add a5,a5,a4
        lw a5,0(a5)
        mv a0,s0
        jalr a5
        addi s1,s1,1
        j 1b
        EPI
        .size f_loop, .-f_loop

FN f_loop5                      # NEGATIVE: the same loop with i <= 4 reads one word past the table (+24)
        PRO
        li s1,0
1:      li a5,4
        bltu a5,s1,9f
        slli a5,s1,2
        lui a4,%hi(g_neg+8)
        addi a4,a4,%lo(g_neg+8)
        add a5,a5,a4
        lw a5,0(a5)
        mv a0,s0
        jalr a5
        addi s1,s1,1
        j 1b
        EPI
        .size f_loop5, .-f_loop5

FN f_store                      # element-set store: node into g_st[i], i <= 3 (table at g_st+16): not g_st+40
        PRO
        li a5,3
        bltu a5,s1,9f
        slli a5,s1,2
        lui a4,%hi(g_st)
        addi a4,a4,%lo(g_st)
        add a5,a5,a4
        sw s0,16(a5)
        EPI
        .size f_store, .-f_store

FN f_swap                       # POSITIVE (decap's .L36): base and index arrive in a5/a4 on one edge, a4/a5 on the other
        PRO
        li a5,3
        bltu a5,s1,9f
        lui a4,%hi(g_ic2)
        addi a4,a4,%lo(g_ic2)
        addi a5,s1,2
        slli a5,a5,2
        bnez s1,1f
        mv a3,a5
        mv a5,a4
        mv a4,a3
1:      add a5,a5,a4
        lw a5,0(a5)
        mv a0,s0
        jalr a5
        EPI
        .size f_swap, .-f_swap

        .section .data.g_ic2,"aw",@progbits
        .globl g_ic2
        .type g_ic2,@object
g_ic2:  .word 0x12345, 0x12345
        .word f_k0, f_k1, f_k0, f_k1
        .word 0x12345, 0x12345, 0x12345, 0x12345, 0x12345, 0x12345, 0x12345, 0x12345, 0x12345, 0x12345
        .size g_ic2, .-g_ic2
        .section .data.g_neg,"aw",@progbits     # the same table, for the negative controls (their unresolved
        .globl g_neg                            # calls receive the table's address, so it escapes)
        .type g_neg,@object
g_neg:  .word 0x12345, 0x12345
        .word f_k0, f_k1, f_k0, f_k1
        .word 0x12345, 0x12345, 0x12345, 0x12345, 0x12345, 0x12345, 0x12345, 0x12345, 0x12345, 0x12345
        .size g_neg, .-g_neg
        .section .data.g_byte,"aw",@progbits    # the same table, for f_byte
        .globl g_byte
        .type g_byte,@object
g_byte:  .word 0x12345, 0x12345
        .word f_k0, f_k1, f_k0, f_k1
        .word 0x12345, 0x12345, 0x12345, 0x12345, 0x12345, 0x12345, 0x12345, 0x12345, 0x12345, 0x12345
        .size g_byte, .-g_byte
        .section .bss.g_st,"aw",@nobits
        .globl g_st
        .type g_st,@object
g_st:   .zero 64
        .size g_st, .-g_st
