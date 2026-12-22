# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
# pt-getie: review 83's controls (its ctl/c_r83.S, CASE 1-7 unchanged), run by controls-retm.sh, plus the
# --const-add bounds check:
#   CASE=8: &g_big + 0x1000 (lui), store at 0: offset 4096 lies in g_big (4104 bytes): a g_big+4096 writer, no escape;
#   CASE=9: &g_big + 0x2000 (lui): offset 8192 is past g_big: the old transfer (unknown offset plus X): g_obj escapes.
# review 83 controls for --null-index (CASE 1,2) and --const-add (CASE 3,4)
#   CASE=1: base is the constant 2040 (or &g_tab); index (a0 & 0x3ff) << 2 up to 0xffc: 2040+0xffc >= 0x1000, so the
#           sum is not on the no-access page: g_obj must escape even with --null-index (catches a rule that ignores
#           the base's value)
#   CASE=5: as CASE=1 but index (a0 & 0x1ff) << 2 up to 0x7fc: 2040+0x7fc < 0x1000: no escape with --null-index
#   CASE=2: base NULL or &g_tab; index loaded from g_ix, which ixa writes as (a0&7)<<2 and ixb as (a0&0x7ff)<<2:
#           an index set whose largest member passes the page: g_obj must escape
#   CASE=3: &g_big + ((a0 & 7) << 2), store: a ranged index, not a constant: the store must reach g_big+28
#   CASE=4: &g_big + (0x1000 or an external's result): not all exact constants: g_obj must escape
#   CASE=6: &g_big + (0 or an external's result): {C 0, X} survives the join (X keeps NULL/0): g_obj must escape
#   CASE=7: &g_big + (0x1000 or (a0&7)<<2): an addend set with a ranged member: the store must reach g_big+28
        .option nopic
        .section .text.rset,"ax",@progbits
        .globl rset
        .type rset,@function
rset:
        lui a5,%hi(g_vp)
        lui a4,%hi(g_tab)
        addi a4,a4,%lo(g_tab)
        sw a4,%lo(g_vp)(a5)
        ret
        .size rset, .-rset
        .section .text.rclear,"ax",@progbits
        .globl rclear
        .type rclear,@function
rclear:
        lui a5,%hi(g_vp)
        .if CASE == 1 || CASE == 5
        addi a4,zero,2040
        sw a4,%lo(g_vp)(a5)
        .else
        sw zero,%lo(g_vp)(a5)
        .endif
        ret
        .size rclear, .-rclear
        .section .text.ixa,"ax",@progbits
        .globl ixa
        .type ixa,@function
ixa:
        andi a0,a0,7
        slli a0,a0,2
        lui a5,%hi(g_ix)
        sw a0,%lo(g_ix)(a5)
        ret
        .size ixa, .-ixa
        .section .text.ixb,"ax",@progbits
        .globl ixb
        .type ixb,@function
ixb:
        andi a0,a0,0x7ff
        slli a0,a0,2
        lui a5,%hi(g_ix)
        sw a0,%lo(g_ix)(a5)
        ret
        .size ixb, .-ixb
        .section .text.nput,"ax",@progbits
        .globl nput
        .type nput,@function
nput:
        addi sp,sp,-16
        sw ra,12(sp)
        sw s3,8(sp)
        .if CASE < 4 || CASE == 5
        lui a4,%hi(g_obj)
        addi a4,a4,%lo(g_obj)
        .endif
        .if CASE == 1 || CASE == 2 || CASE == 5
        lui a5,%hi(g_vp)
        lw a5,%lo(g_vp)(a5)
        .if CASE == 1
        andi a0,a0,0x3ff
        slli a0,a0,2
        .elseif CASE == 5
        andi a0,a0,0x1ff
        slli a0,a0,2
        .else
        lui a3,%hi(g_ix)
        lw a0,%lo(g_ix)(a3)
        .endif
        add a5,a5,a0
        sw a4,0(a5)
        .elseif CASE == 3
        lui s3,%hi(g_big)
        addi s3,s3,%lo(g_big)
        andi a0,a0,7
        slli a0,a0,2
        add a5,a0,s3
        sw a4,0(a5)
        .elseif CASE == 8 || CASE == 9
        lui s3,%hi(g_big)
        addi s3,s3,%lo(g_big)
        lui a4,%hi(g_obj)
        addi a4,a4,%lo(g_obj)
        .if CASE == 8
        lui a5,0x1
        .else
        lui a5,0x2
        .endif
        add a5,a5,s3
        sw a4,0(a5)
        .elseif CASE == 7
        lui s3,%hi(g_big)
        addi s3,s3,%lo(g_big)
        lui a5,0x1
        beqz a1,1f
        andi a5,a0,7
        slli a5,a5,2
1:      lui a4,%hi(g_obj)
        addi a4,a4,%lo(g_obj)
        add a5,a5,s3
        sw a4,0(a5)
        .else
        lui s3,%hi(g_big)
        addi s3,s3,%lo(g_big)
        .if CASE == 6
        li a5,0
        .else
        lui a5,0x1
        .endif
        beqz a0,1f
        call ext_get
        mv a5,a0
1:      lui a4,%hi(g_obj)
        addi a4,a4,%lo(g_obj)
        add a5,a5,s3
        sw a4,-28(a5)
        .endif
        lw s3,8(sp)
        lw ra,12(sp)
        addi sp,sp,16
        ret
        .size nput, .-nput
        .section .bss.g_vp,"aw",@nobits
        .globl g_vp
g_vp:   .zero 4
        .section .bss.g_ix,"aw",@nobits
        .globl g_ix
g_ix:   .zero 4
        .section .bss.g_tab,"aw",@nobits
        .globl g_tab
g_tab:  .zero 64
        .section .bss.g_big,"aw",@nobits
        .globl g_big
g_big:  .zero 4104
        .section .bss.g_obj,"aw",@nobits
        .globl g_obj
g_obj:  .zero 16
