# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
# pt-ppbases controls (ppbases/controls-ppbases.sh), flash side. Each function allocates a node (s0) and either
# stores it through a pointer loaded from a global (store-through-untracked unless the base is tracked or NULL) or
# passes it to a call through a table (indirect-unresolved unless the index stays inside the table's f_k0/f_k1
# words). Every table has its own copy, because an unresolved call escapes the table it read.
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
        .macro PRO                     # s0 = a fresh node (or return)
        addi sp,sp,-16
        sw ra,12(sp)
        sw s0,8(sp)
        sw s1,4(sp)
        li a0,1008
        OSI 372
        mv s0,a0
        beqz a0,9f
        .endm
        .macro EPI
9:      lw s1,4(sp)
        lw s0,8(sp)
        lw ra,12(sp)
        addi sp,sp,16
        ret
        .endm
        .macro STVIA sym               # *(sym) = node
        lui a5,%hi(\sym)
        lw a5,%lo(\sym)(a5)
        sw s0,0(a5)
        .endm
        .macro CALLI tab               # tab[2 + s1](node)
        slli a5,s1,2
        lui a4,%hi(\tab+8)
        addi a4,a4,%lo(\tab+8)
        add a5,a5,a4
        lw a5,0(a5)
        mv a0,s0
        jalr a5
        .endm
        .macro TABLE name              # 2 data words, f_k0 f_k1 f_k0 f_k1, 10 data words (64 bytes)
        .section .data.\name,"aw",@progbits
        .globl \name
        .type \name,@object
\name:  .word 0x12345, 0x12345
        .word f_k0, f_k1, f_k0, f_k1
        .word 0x12345, 0x12345, 0x12345, 0x12345, 0x12345, 0x12345, 0x12345, 0x12345, 0x12345, 0x12345
        .size \name, .-\name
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

# ---- --count-loops: for (i = 0; i != K; i++) tab[2 + i](node), compiled as a do-while with `bne i, K`
FN f_cl4                        # POSITIVE: K = 4, the table's four entries: resolved with --count-loops
        PRO
        li s1,0
1:      CALLI g_cl4
        addi s1,s1,1
        li a5,4
        bne s1,a5,1b
        EPI
        .size f_cl4, .-f_cl4
FN f_cl5                        # NEGATIVE: K = 5 reads the data word after the table
        PRO
        li s1,0
1:      CALLI g_cl5
        addi s1,s1,1
        li a5,5
        bne s1,a5,1b
        EPI
        .size f_cl5, .-f_cl5
FN f_clstart                    # NEGATIVE: starts at 5 > K - 1, so i wraps around before it reaches K
        PRO
        li s1,5
1:      CALLI g_clstart
        addi s1,s1,1
        li a5,4
        bne s1,a5,1b
        EPI
        .size f_clstart, .-f_clstart
FN f_cldef                      # NEGATIVE: a second definition of i in the loop (i |= 4 on one path)
        PRO
        li s1,0
1:      CALLI g_cldef
        beqz a0,2f
        ori s1,s1,4
2:      addi s1,s1,1
        li a5,4
        bne s1,a5,1b
        EPI
        .size f_cldef, .-f_cldef
FN f_clstep                     # NEGATIVE: step 3 can jump over K (0, 3, 6, ...)
        PRO
        li s1,0
1:      CALLI g_clstep
        addi s1,s1,3
        li a5,4
        bne s1,a5,1b
        EPI
        .size f_clstep, .-f_clstep
FN f_clinner                    # NEGATIVE: an inner cycle may run the increment more than once per iteration
        PRO
        li s1,0
1:      CALLI g_clinner
2:      addi s1,s1,1
        beqz a0,2b
        li a5,4
        bne s1,a5,1b
        EPI
        .size f_clinner, .-f_clinner

# ---- --data-zero: a pointer read from initialised data
FN f_dz                         # POSITIVE: a zero, unrelocated .data word reads NULL: no escape
        PRO
        STVIA g_dz
        EPI
        .size f_dz, .-f_dz
FN f_dnz                        # NEGATIVE: a non-zero unrelocated .data word stays X: the node escapes
        PRO
        STVIA g_dnz
        EPI
        .size f_dnz, .-f_dnz
FN f_dzst                       # NEGATIVE: a zero .data word that code stores an unknown value into reads that value
        PRO
        lui a5,%hi(g_dzst)
        sw a1,%lo(g_dzst)(a5)
        STVIA g_dzst
        EPI
        .size f_dzst, .-f_dzst

# ---- --rom-init: ROM data names (rom_mini.ld)
FN f_rz                         # POSITIVE: p_zero lies in the ROM clear table's range: reads NULL, no escape
        PRO
        STVIA p_zero
        EPI
        .size f_rz, .-f_rz
FN f_rnz                        # NEGATIVE: p_nz lies outside every cleared range: X, the node escapes
        PRO
        STVIA p_nz
        EPI
        .size f_rnz, .-f_rnz
FN f_rro                        # POSITIVE: p_ro (ROM read-only data) holds &rom_obj: a field write, no escape
        PRO
        STVIA p_ro
        EPI
        .size f_rro, .-f_rro
FN f_rset                       # rom_set (a ROM body: lui 0x3fce0; sw a0,-1688) stores into p_set+0
        PRO
        mv a0,s0
        call rom_set
        EPI
        .size f_rset, .-f_rset

# ---- --ctz-range: tab[1 + __ctzsi2(x)](node); __ctzsi2 returns 0..31, or -1 for 0
FN f_ctz                        # POSITIVE: 33 entries (index 0..32): resolved
        PRO
        mv a0,s1
        call __ctzsi2
        addi a0,a0,1
        slli a5,a0,2
        lui a4,%hi(g_ctz)
        addi a4,a4,%lo(g_ctz)
        add a5,a5,a4
        lw a5,0(a5)
        mv a0,s0
        jalr a5
        EPI
        .size f_ctz, .-f_ctz
FN f_ctzlo                      # REVIEW-67 NEGATIVE: tab[__ctzsi2(x)] with the table at g_ctzlo+4 (32 entries); -1 reads g_ctzlo+0
        PRO
        mv a0,s1
        call __ctzsi2
        slli a5,a0,2
        lui a4,%hi(g_ctzlo)
        addi a4,a4,%lo(g_ctzlo)
        addi a4,a4,4
        add a5,a5,a4
        lw a5,0(a5)
        mv a0,s0
        jalr a5
        EPI
        .size f_ctzlo, .-f_ctzlo
FN f_ctzn                       # NEGATIVE: the same with 32 entries; index 32 reads the data word after them
        PRO
        mv a0,s1
        call __ctzsi2
        addi a0,a0,1
        slli a5,a0,2
        lui a4,%hi(g_ctzn)
        addi a4,a4,%lo(g_ctzn)
        add a5,a5,a4
        lw a5,0(a5)
        mv a0,s0
        jalr a5
        EPI
        .size f_ctzn, .-f_ctzn

        TABLE g_cl4
        TABLE g_cl5
        TABLE g_clstart
        TABLE g_cldef
        TABLE g_clstep
        TABLE g_clinner
        .section .data.g_dz,"aw",@progbits
        .globl g_dz
g_dz:   .word 0
        .section .data.g_dnz,"aw",@progbits
        .globl g_dnz
g_dnz:  .word 0x3fc90000
        .section .data.g_dzst,"aw",@progbits
        .globl g_dzst
g_dzst: .word 0
        .section .data.g_ctz,"aw",@progbits
        .globl g_ctz
g_ctz:  .rept 33
        .word f_k0
        .endr
        .word 0x12345
        .section .data.g_ctzn,"aw",@progbits
        .globl g_ctzn
g_ctzn: .rept 32
        .word f_k0
        .endr
        .word 0x12345
        .section .data.g_ctzlo,"aw",@progbits
        .globl g_ctzlo
g_ctzlo: .word 0x12345
        .rept 32
        .word f_k0
        .endr
        .word 0x12345
