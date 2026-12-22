# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
# pt-getie --const-add controls (controls-retm.sh; the cnx_sta_leave+0x192 shape: a large offset into a global
# built as `lui r,1; add r,r,base`). bput stores &g_obj through the sum:
#   CASE=1: &g_big + 0x1000, store at -28: g_big+4068; g_obj does not escape with the option and the store is a
#           g_big+4068 writer;
#   CASE=2: &g_big + a0 (not a constant): unknown offset plus X as before, g_obj escapes either way;
#   CASE=3: (&g_big + 4100) + 0xfffff000 (-4096), store at 0: a g_big+4 writer (the constant is signed).
        .option nopic
        .section .text.bput,"ax",@progbits
        .globl bput
        .type bput,@function
bput:
        lui a4,%hi(g_obj)
        addi a4,a4,%lo(g_obj)
        .if CASE == 3
        lui s3,%hi(g_big+4100)
        addi s3,s3,%lo(g_big+4100)
        lui a5,0xfffff
        add a5,a5,s3
        sw a4,0(a5)
        .else
        lui s3,%hi(g_big)
        addi s3,s3,%lo(g_big)
        .if CASE == 2
        add a5,a0,s3
        .else
        lui a5,0x1
        add a5,a5,s3
        .endif
        sw a4,-28(a5)
        .endif
        ret
        .size bput, .-bput
        .section .bss.g_big,"aw",@nobits
        .globl g_big
g_big:  .zero 4104
        .section .bss.g_obj,"aw",@nobits
        .globl g_obj
g_obj:  .zero 16
