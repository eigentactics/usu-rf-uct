# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
# pt-getie: review 83 re-check's controls for the --const-add bounds check (its ctl/c_r83b.S, unchanged below),
# run by controls-retm.sh with --index --null-edges --alloc node=372:1008.
# review 83 re-check: bounds check ends.  CASE=1: &g_big + 0xfffff000 (-4096): negative offset, must fall back (g_obj escapes)
#   CASE=2: node (1008-byte --alloc) + 0x1000: past the allocation, must fall back (g_obj escapes)
#   CASE=3: node + 1000 (add of an exact constant): in bounds, kept: no escape
        .option nopic
        .section .text.bput,"ax",@progbits
        .globl bput
        .type bput,@function
bput:
        addi sp,sp,-16
        sw ra,12(sp)
        .if CASE == 1
        lui s3,%hi(g_big)
        addi s3,s3,%lo(g_big)
        lui a5,0xfffff
        .else
        li a0,1008
        lui a5,%hi(g_osi_funcs_p)
        lw a5,%lo(g_osi_funcs_p)(a5)
        lw a5,372(a5)
        jalr a5
        mv s3,a0
        beqz s3,9f
        .if CASE == 2
        lui a5,0x1
        .else
        li a5,1000
        .endif
        .endif
        lui a4,%hi(g_obj)
        addi a4,a4,%lo(g_obj)
        add a5,a5,s3
        sw a4,0(a5)
9:      lw ra,12(sp)
        addi sp,sp,16
        ret
        .size bput, .-bput
        .section .bss.g_big,"aw",@nobits
        .globl g_big
g_big:  .zero 4104
        .section .bss.g_obj,"aw",@nobits
        .globl g_obj
g_obj:  .zero 16
