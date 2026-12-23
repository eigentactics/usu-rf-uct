# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
# review 96: --ind-multi-ext stack-escape join. mx96(sel, p): the target is ext_a or ext_b (by sel); a0 is a
# frame address. ext_b retains its argument (the frame escapes on that path), ext_a only reads it. After the
# call &g_obj is spilled to the frame: on the ext_b path the frame has escaped, so g_obj must escape
# (spill-to-escaped-stack). The join must OR the stack-escape flag.
        .option nopic
        .section .text.mx96,"ax",@progbits
        .globl mx96
        .type mx96,@function
mx96:
        addi sp,sp,-16
        sw ra,12(sp)
        beqz a0,1f
        lui a5,%hi(ext_a)
        addi a5,a5,%lo(ext_a)
        j 2f
1:      lui a5,%hi(ext_b)
        addi a5,a5,%lo(ext_b)
2:      addi a0,sp,0
        jalr a5
        lui a4,%hi(g_obj)
        addi a4,a4,%lo(g_obj)
        sw a4,4(sp)
        li a0,0
        lw ra,12(sp)
        addi sp,sp,16
        ret
        .size mx96, .-mx96
        .section .bss.g_obj,"aw",@nobits
        .globl g_obj
g_obj:  .zero 64
